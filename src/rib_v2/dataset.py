"""Ratio-based dataset for the rib surrogate (circular holes, fixed airfoil and spar positions).

Inputs (ratios):  th = t/h, rd = d/h_local, phi = crushing / (crushing + air), fwh = flange width / h, n holes.
Outputs:          Lam = lambda1 P h / (E t^3)      buckling number (same form as N in NASA CR-132548, p. 18)
                  Sig = sigma_vm,hole h t / P      hole-edge stress number (0 for a solid web)
                  Del = u_max E t / P              deflection number
                  with P = air + crushing per cap, h = mean web depth between spars.
Two classical edge-support bounds, both with cap loads in the web plane (Kuhn, NACA ARR June 1942, "Edge support":
real structures lie between ideally supported and ideally clamped):
    'hinged'  web edge UZ = 0, free to rotate        -> lower bound, used for design
    'clamped' web edge UZ = ROTX = 0                 -> upper bound
Superseded: rivet_line_dataset.csv put the load on the flange centre line. That eccentricity bent the web by up to
30 thicknesses before buckling, outside the validity of linear buckling. Kept as a sensitivity study only.

Training uses ONE rib size (chord 1500 mm). Test cases use other chords, stiffnesses and load levels.
    uv run python -m rib_v2.dataset [workers]      (resumes: finished cases are skipped)
"""
import csv
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace

from scipy.stats import qmc

from apdl_pipeline.paths import REPO_ROOT, RUN_ROOT
from apdl_pipeline.runner import run_ansys_batch
from rib_v2.apdl_shell import BCSpec, CaseSpec, MeshSpec, generate
from rib_v2.geometry import analytic_mass_kg, check_holes, hole_layout
from rib_v2.loads import load_set, mean_box_depth
from rib_v2.reference import Material, Reference, Rib

CSV = REPO_ROOT / "data" / "v2_surrogate" / "dataset.csv"
BOUNDS = {"th": (0.0025, 0.0110), "rd": (0.20, 0.60), "phi": (0.0, 0.92), "fwh": (0.07, 0.125)}
SUPPORTS = ("hinged", "clamped")
FIELDS = ["name", "group", "support", "n", "th", "rd", "phi", "fwh", "chord", "h", "t", "E", "P", "esize", "ok",
          "lam1", "lam2", "svm_web", "svm_hole", "u_max", "mass_kg", "mass_analytic_kg", "f_applied", "reaction",
          "n_elem", "Lam", "Sig", "Del", "wall_s", "error"]


def make_rib(chord: float, fwh: float, E: float = 72400.0, skin_t: float | None = None) -> tuple[Reference, float]:
    rib = Rib(chord=chord, skin_t=0.8 * chord / 1500 if skin_t is None else skin_t)
    h = mean_box_depth(Reference(rib=rib))
    return Reference(rib=replace(rib, flange_w=fwh * h), material=Material(E=E)), h


def solve(name, group, support, n, th, rd, phi, fwh, chord=1500.0, E=72400.0, P=2000.0, esize=4.0, skin_t=None) -> dict:
    ref, h = make_rib(chord, fwh, E, skin_t)
    t = th * h
    rd = rd if n else 0.0
    holes = hole_layout(ref.rib, n, rd) if n else []
    rec = dict(name=name, group=group, support=support, n=n, th=th, rd=rd, phi=phi, fwh=fwh, chord=chord, h=h, t=t,
               E=E, P=P, esize=esize, ok=False)
    valid, msg = check_holes(ref.rib, holes)
    if not valid:
        return {**rec, "error": msg}
    air, up = (1 - phi) * P, ref.rib.upper_share
    ls = replace(load_set(ref, "LC3", "limit"), P_air_top=up * air, P_air_bot=(1 - up) * air, W_crush=phi * P)
    spec = CaseSpec(t_web=t, holes=holes, loads=ls, mesh=MeshSpec(esize=esize * chord / 1500),
                    bc=BCSpec(cap_rotx=support == "clamped", load_line="web"), n_modes=2)
    wd = RUN_ROOT / "v2_surrogate" / name
    t0 = time.time()
    r = run_ansys_batch(generate(ref, spec, name), wd, jobname="rib", timeout_sec=600)
    q = r.results
    rec.update(ok=r.success, wall_s=round(time.time() - t0, 1), error=r.error_message or "")
    if r.success:
        rec.update(lam1=q["lambda_1"], lam2=q["lambda_2"], svm_web=q["svm_max_web"], svm_hole=q["svm_max_hole"],
                   u_max=q["u_max"], mass_kg=q["mass_kg"],
                   mass_analytic_kg=analytic_mass_kg(ref.rib, holes, t, ref.material.rho),
                   f_applied=q["f_applied_y"], reaction=q["reaction_y"], n_elem=q["n_elem"],
                   Lam=q["lambda_1"] * P * h / (E * t**3), Sig=q["svm_max_hole"] * h * t / P, Del=q["u_max"] * E * t / P)
        shutil.rmtree(wd, ignore_errors=True)
    return rec


def design() -> list[dict]:
    """240 holed + 40 solid training cases at chord 1500, 40 test cases on other ribs; each for both supports."""
    lo = [BOUNDS[k][0] for k in ("th", "rd", "phi", "fwh")]
    hi = [BOUNDS[k][1] for k in ("th", "rd", "phi", "fwh")]
    jobs = []
    for n, m in ((0, 40), (1, 80), (2, 80), (3, 80)):
        for i, x in enumerate(qmc.scale(qmc.LatinHypercube(4, seed=10 + n).random(m), lo, hi)):
            jobs.append(dict(name=f"tr_n{n}_{i:03d}", group="train", n=n, th=x[0], rd=x[1], phi=x[2], fwh=x[3]))
    Y = qmc.scale(qmc.LatinHypercube(7, seed=77).random(40), lo + [900.0, 60000.0, 300.0], hi + [1900.0, 210000.0, 8000.0])
    for i, x in enumerate(Y):
        jobs.append(dict(name=f"te_{i:03d}", group="test", n=i % 4, th=x[0], rd=x[1], phi=x[2], fwh=x[3], chord=x[4],
                         E=x[5], P=x[6]))
    return [{**j, "name": f"{j['name']}_{s}", "support": s} for j in jobs for s in SUPPORTS]


def read(path=CSV) -> list[dict]:
    if not path.exists():
        return []
    text = {"name", "group", "support", "error", "ok"}
    with open(path, newline="") as f:
        rows = [{k: (v if k in text else (float(v) if v else None)) for k, v in r.items()} for r in csv.DictReader(f)]
    for r in rows:
        r["ok"], r["n"] = r["ok"] == "True", int(r["n"])
    return rows


def run_jobs(jobs: list[dict], path=CSV, workers: int = 5) -> list[dict]:
    path.parent.mkdir(parents=True, exist_ok=True)
    done = {r["name"] for r in read(path) if r["ok"]}
    todo = [j for j in jobs if j["name"] not in done]
    lock, t0 = threading.Lock(), time.time()
    new = not path.exists()
    with open(path, "a", newline="") as f, ThreadPoolExecutor(workers) as ex:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore", lineterminator="\n")
        if new:
            w.writeheader()
        for k, fut in enumerate(as_completed([ex.submit(solve, **j) for j in todo]), 1):
            rec = fut.result()
            with lock:
                w.writerow(rec)
                f.flush()
            if not rec["ok"]:
                print("FAILED", rec["name"], rec.get("error"), flush=True)
            if k % 100 == 0 or k == len(todo):
                print(f"{k}/{len(todo)} done, {time.time() - t0:.0f} s", flush=True)
    return read(path)


if __name__ == "__main__":
    rows = run_jobs(design(), workers=int(sys.argv[1]) if len(sys.argv) > 1 else 5)
    print(len(rows), "rows,", sum(r["ok"] for r in rows), "ok")
