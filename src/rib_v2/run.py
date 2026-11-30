"""Run one rib case through MAPDL and return a flat result record (also written as results.json)."""
import json
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

from apdl_pipeline.paths import RUN_ROOT, REPO_ROOT
from apdl_pipeline.runner import run_ansys_batch
from rib_v2.apdl_shell import BCSpec, CaseSpec, MeshSpec, generate
from rib_v2.geometry import analytic_mass_kg, check_holes, hole_layout
from rib_v2.loads import load_set
from rib_v2.reference import Reference

V2_RUNS = RUN_ROOT / "v2"
BULK_EXT = (".full", ".esav", ".db", ".emat", ".mode", ".ldhi", ".rdb", ".r001", ".page")


def git_commit_hash() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    except Exception:
        return "unknown"


def run_case(name: str, t_web: float, n_holes: int = 0, r_d: float = 0.0, offset: float = 0.0,
             case: str = "LC3", level: str = "limit", mesh: MeshSpec | None = None, bc: BCSpec | None = None,
             ref: Reference | None = None, keep_rst: bool = True, timeout: int = 600, **load_kw) -> dict:
    ref = ref or Reference()
    mesh = mesh or MeshSpec()
    bc = bc or BCSpec()
    holes = hole_layout(ref.rib, n_holes, r_d, offset) if n_holes else []
    ok, msg = check_holes(ref.rib, holes)
    rec = {"name": name, "t_web": t_web, "n_holes": n_holes, "r_d": r_d, "offset": offset,
           "case": case, "level": level, "esize": mesh.esize, "spar_clamped": bc.spar_clamped,
           "cap_uz": bc.cap_uz, "cap_rotx": bc.cap_rotx, "geom_ok": ok, "geom_msg": msg, "commit": git_commit_hash()}
    if not ok:
        rec["status"] = "INVALID_GEOMETRY"
        return rec
    ls = load_set(ref, case, level, **load_kw)
    rec.update({f"load_{k}": v for k, v in asdict(ls).items() if isinstance(v, float)})
    rec["mass_analytic_kg"] = analytic_mass_kg(ref.rib, holes, t_web, ref.material.rho)
    spec = CaseSpec(t_web=t_web, holes=holes, loads=ls, mesh=mesh, bc=bc)
    workdir = V2_RUNS / name
    t0 = time.time()
    res = run_ansys_batch(generate(ref, spec, title=name), workdir, jobname="rib", timeout_sec=timeout)
    rec["wall_s"] = round(time.time() - t0, 1)
    rec["status"] = "PASS" if res.success else "FAIL"
    rec["error"] = res.error_message
    rec.update(res.results)
    for p in workdir.iterdir():
        if p.suffix.lower() in BULK_EXT or (not keep_rst and p.suffix.lower() == ".rst"):
            try:
                p.unlink()
            except OSError:
                pass
    (workdir / "results.json").write_text(json.dumps(rec, indent=2))
    return rec


if __name__ == "__main__":
    r = run_case("smoke_solid_t08_LC3_limit", 0.8)
    print(json.dumps(r, indent=2))
