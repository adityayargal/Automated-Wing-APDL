"""Central path configuration (replaces the hard-coded WSL paths of the original pipeline).

Environment variables (all optional):
    ANSYS_EXE      full path to the MAPDL executable
                   (default: C:\\Program Files\\ANSYS Inc\\v221\\ansys\\bin\\winx64\\ANSYS221.exe)
    APDL_RUN_ROOT  folder for solver working directories (default: <repo>/runs, git-ignored)
    APDL_OUT_ROOT  folder for CSVs/plots produced by the scripts (default: <repo>/outputs, git-ignored)

Original mapping: /mnt/c/ribtest -> RUN_ROOT, /home/adii/APDL_API -> OUT_ROOT.
"""
import os
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

ANSYS_EXE = os.environ.get(
    "ANSYS_EXE", r"C:\Program Files\ANSYS Inc\v221\ansys\bin\winx64\ANSYS221.exe"
)
RUN_ROOT = Path(os.environ.get("APDL_RUN_ROOT", REPO_ROOT / "runs"))
OUT_ROOT = Path(os.environ.get("APDL_OUT_ROOT", REPO_ROOT / "outputs"))
LEGACY_RESULTS = REPO_ROOT / "legacy" / "results"

RUN_ROOT.mkdir(parents=True, exist_ok=True)
OUT_ROOT.mkdir(parents=True, exist_ok=True)


def mirror(src, dst) -> None:
    """Copy a produced artifact (file) into OUT_ROOT; replaces the old `cp` to the WSL project dir."""
    src, dst = Path(src), Path(dst)
    if src.resolve() == dst.resolve():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
