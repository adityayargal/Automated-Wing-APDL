"""Native-Windows MAPDL batch runner (ported from the original WSL runner).

Behaviour kept from the original: stale-file cleanup, CRLF input, detached stdin,
timeout, `.err` parsing, `results.txt` parsing.
"""
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

from apdl_pipeline.paths import ANSYS_EXE


@dataclass
class RunResult:
    jobname: str
    workdir: Path
    exit_code: int
    success: bool
    results: Dict[str, float] = field(default_factory=dict)
    err_tail: str = ""
    out_tail: str = ""
    error_message: Optional[str] = None


def ansys_command(inp_path: Path, out_path: Path, jobname: str, workdir: Path, ansys_exe: str = ANSYS_EXE) -> list:
    return [
        ansys_exe, "-b",
        "-i", str(Path(inp_path).resolve()),
        "-o", str(Path(out_path).resolve()),
        "-j", jobname,
        "-dir", str(Path(workdir).resolve()),
        "-np", "1",
    ]


def run_raw(inp_path: Path, out_path: Path, jobname: str, workdir: Path, timeout_sec: int = 120) -> int:
    """Run an existing .inp file (used by scripts that export nodal tables)."""
    proc = subprocess.run(
        ansys_command(inp_path, out_path, jobname, workdir),
        cwd=str(workdir), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout_sec,
    )
    return proc.returncode


def run_ansys_batch(
    inp_content: str,
    workdir: Path,
    jobname: str = "job",
    timeout_sec: int = 120,
    ansys_exe: str = ANSYS_EXE,
) -> RunResult:
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)

    for ext in [".lock", ".err", ".out", ".rst", ".db", ".mntr"]:
        stale = workdir / f"{jobname}{ext}"
        if stale.exists():
            try:
                stale.unlink()
            except OSError:
                pass
    res_txt = workdir / "results.txt"
    if res_txt.exists():
        try:
            res_txt.unlink()
        except OSError:
            pass

    inp_path = workdir / f"{jobname}.inp"
    crlf = inp_content.replace("\r\n", "\n").replace("\n", "\r\n")
    inp_path.write_bytes(crlf.encode("ascii"))
    out_path = workdir / f"{jobname}.out"
    err_path = workdir / f"{jobname}.err"

    try:
        proc = subprocess.run(
            ansys_command(inp_path, out_path, jobname, workdir, ansys_exe),
            cwd=str(workdir), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout_sec,
        )
        exit_code = proc.returncode
    except subprocess.TimeoutExpired:
        return RunResult(jobname, workdir, -1, False, error_message=f"Timeout of {timeout_sec}s expired.")
    except FileNotFoundError:
        return RunResult(jobname, workdir, -1, False,
                         error_message=f"ANSYS executable not found: {ansys_exe} (set ANSYS_EXE)")

    err_text, has_errors = "", False
    if err_path.exists():
        err_text = err_path.read_text(errors="ignore").strip()
        has_errors = any("*** ERROR ***" in l or "PROBLEM TERMINATED BY INDICATED ERROR" in l
                         for l in err_text.splitlines())

    out_tail = ""
    if out_path.exists():
        out_tail = "".join(out_path.read_text(errors="ignore").splitlines(keepends=True)[-35:])

    results: Dict[str, float] = {}
    if res_txt.exists():
        for line in res_txt.read_text(errors="ignore").splitlines():
            parts = line.split()
            if len(parts) >= 2:
                try:
                    results[parts[0]] = float(parts[1])
                except ValueError:
                    pass

    success = exit_code == 0 and not has_errors and len(results) > 0
    return RunResult(
        jobname, workdir, exit_code, success, results, err_text, out_tail,
        None if success else f"Run completed with errors or missing results (exit_code={exit_code}).",
    )
