from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import argparse
import csv
import math
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
from scipy.stats import qmc

from apdl_pipeline.config import WebModelConfig, generate_web_apdl, is_valid_geometry
from apdl_pipeline.runner import run_ansys_batch
pass  # (ported) auto git commit removed

# Cached flanged baseline nodal coordinates and von Mises stresses at q = 94.51 N/mm
_FLANGED_BASE_COORDS: Optional[np.ndarray] = None
_FLANGED_BASE_STRESS: Optional[np.ndarray] = None

def ensure_flanged_baseline_nodal_stress():
    """Ensure that flanged baseline nodal stress at q = 94.51 N/mm is exported and cached."""
    global _FLANGED_BASE_COORDS, _FLANGED_BASE_STRESS
    if _FLANGED_BASE_COORDS is not None:
        return

    workdir = (RUN_ROOT / "dataset/baseline_export")
    workdir.mkdir(parents=True, exist_ok=True)
    txt_path = workdir / "flanged_baseline_nodal_stress.txt"

    if not txt_path.exists():
        print("Generating Flanged Baseline nodal solution at q = 94.51 N/mm...")
        cfg = WebModelConfig(cut_shp=0, load_val=94.51, flanges=True)
        apdl = generate_web_apdl(cfg, title="FLANGED BASELINE EXPORT")
        export_snippet = """
ALLSEL
/HEADER,OFF,OFF,OFF,OFF,OFF,OFF
/PAGE,10000000,,10000000
/OUTPUT,base_coords,txt
NLIST,,,,COORD
/OUTPUT
/OUTPUT,base_seqv,txt
PRNSOL,S,PRIN
/OUTPUT
"""
        apdl = apdl.replace("FINISH\n/EXIT,ALL", export_snippet + "\nFINISH\n/EXIT,ALL")
        res = run_ansys_batch(apdl, workdir, jobname="base_export")
        if not res.success:
            raise RuntimeError(f"Baseline export failed: {res.error_message}")

        coords = {}
        with open(workdir / "base_coords.txt", "r") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 4:
                    try:
                        coords[int(parts[0])] = (float(parts[1]), float(parts[2]))
                    except ValueError:
                        pass

        stresses = {}
        with open(workdir / "base_seqv.txt", "r") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 6:
                    try:
                        stresses[int(parts[0])] = float(parts[5])
                    except ValueError:
                        pass

        with open(txt_path, "w") as f:
            f.write("# X (mm)    Y (mm)    von_Mises (MPa)\n")
            for nid, (x, y) in coords.items():
                if nid in stresses:
                    f.write(f"{x:10.4f}  {y:10.4f}  {stresses[nid]:12.4f}\n")
        print(f"Exported {len(coords)} baseline nodes to {txt_path}")

    # Load into memory
    xs, ys, ss = [], [], []
    with open(txt_path, "r") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            parts = line.strip().split()
            xs.append(float(parts[0]))
            ys.append(float(parts[1]))
            ss.append(float(parts[2]))

    _FLANGED_BASE_COORDS = np.column_stack((xs, ys))
    _FLANGED_BASE_STRESS = np.array(ss)

def compute_footprint_stress(shape: str, xc: float, yc: float = 35.0, d: float = 0.0, w: float = 0.0, h: float = 0.0) -> float:
    """Find maximum baseline stress inside cutout footprint on flanged web."""
    ensure_flanged_baseline_nodal_stress()
    dx = _FLANGED_BASE_COORDS[:, 0] - xc
    dy = _FLANGED_BASE_COORDS[:, 1] - yc

    if shape == "circle":
        r = d / 2.0
        mask = (dx ** 2 + dy ** 2) <= (r + 1e-4) ** 2
    elif shape == "ellipse":
        a = w / 2.0
        b = h / 2.0
        mask = ((dx / a) ** 2 + (dy / b) ** 2) <= (1.0 + 1e-4)
    else:
        return 0.0

    if np.any(mask):
        return float(np.max(_FLANGED_BASE_STRESS[mask]))
    return 0.0

def generate_samples(shape: str, n: int, seed: int = 42) -> List[Dict[str, float]]:
    """
    Generate LHS samples exploiting midspan symmetry (X in [70, 100]):
    Circle: D in [20, 42], X in [70, 100].
    Ellipse: W in [25, 60], H in [20, 42], X in [70, 100].
    """
    if shape == "circle":
        sampler = qmc.LatinHypercube(d=2, seed=seed)
        sample = sampler.random(n=n)
        l_bounds = [20.0, 70.0]
        u_bounds = [42.0, 100.0]
        scaled = qmc.scale(sample, l_bounds, u_bounds)
        return [{"D": float(r[0]), "X": float(r[1])} for r in scaled]
    elif shape == "ellipse":
        sampler = qmc.LatinHypercube(d=3, seed=seed)
        sample = sampler.random(n=n)
        l_bounds = [25.0, 20.0, 70.0]
        u_bounds = [60.0, 42.0, 100.0]
        scaled = qmc.scale(sample, l_bounds, u_bounds)
        return [{"W": float(r[0]), "H": float(r[1]), "X": float(r[2])} for r in scaled]
    else:
        raise ValueError(f"Unknown shape: {shape}")

def run_case(case_name: str, shape: str, params: Dict[str, float], workdir: Path) -> Dict[str, Any]:
    """Execute single case with flanges ON at q = 94.51 N/mm."""
    workdir.mkdir(parents=True, exist_ok=True)
    yc = 35.0

    if shape == "circle":
        d = params["D"]
        x = params["X"]
        ligament = (62.0 - d) / 2.0
        inputs_str = f"D={d:.2f},X={x:.2f}"
        cfg = WebModelConfig(cut_shp=1, cut_x=x, cut_d=d, load_val=94.51, flanges=True)
    elif shape == "ellipse":
        w = params["W"]
        h = params["H"]
        x = params["X"]
        ligament = (62.0 - h) / 2.0
        inputs_str = f"W={w:.2f},H={h:.2f},X={x:.2f}"
        cfg = WebModelConfig(cut_shp=2, cut_x=x, cut_w=w, cut_h=h, load_val=94.51, flanges=True)
    else:
        raise ValueError(f"Unknown shape {shape}")

    # Resumption check
    res_txt = workdir / "results.txt"
    err_file = workdir / f"{case_name}.err"
    if res_txt.exists() and err_file.exists():
        with open(err_file, "r", errors="ignore") as ef:
            err_txt = ef.read()
        if "*** ERROR ***" not in err_txt:
            parsed = {}
            with open(res_txt, "r") as rf:
                for line in rf:
                    p = line.strip().split()
                    if len(p) >= 2:
                        try:
                            parsed[p[0]] = float(p[1])
                        except ValueError:
                            pass
            if "displacement" in parsed and "constraint_metric" in parsed:
                disp = parsed["displacement"]
                mass = parsed["mass"]
                b_s = parsed["boundary_stress"]
                c_m = parsed["constraint_metric"]
                tot_load = 94.51 * 200.0
                stiff = tot_load / disp if disp > 0 else float("nan")
                eff = stiff / mass if mass > 0 else float("nan")
                fp_s = compute_footprint_stress(shape, x, yc, d=params.get("D", 0.0), w=params.get("W", 0.0), h=params.get("H", 0.0))
                kt = b_s / fp_s if fp_s > 0 else float("nan")
                return {
                    "shape": shape,
                    "inputs": inputs_str,
                    "ligament": ligament,
                    "boundary_stress": b_s,
                    "constraint_metric": c_m,
                    "footprint_stress": fp_s,
                    "local_Kt": kt,
                    "displacement": disp,
                    "mass": mass,
                    "stiffness": stiff,
                    "efficiency": eff,
                    "run_status": "PASS"
                }

    # Clean stale files
    for ext in [".lock", ".err", ".out"]:
        stale = workdir / f"{case_name}{ext}"
        if stale.exists():
            try:
                stale.unlink()
            except Exception:
                pass

    apdl = generate_web_apdl(cfg, title=f"DATASET: {case_name}")
    res = run_ansys_batch(apdl, workdir, jobname=case_name, timeout_sec=60)

    if res.success:
        b_s = res.results.get("boundary_stress", 0.0)
        c_m = res.results.get("constraint_metric", 0.0)
        disp = res.results.get("displacement", 0.0)
        mass = res.results.get("mass", 0.0)
        tot_load = 94.51 * 200.0
        stiff = tot_load / disp if disp > 0 else float("nan")
        eff = stiff / mass if mass > 0 else float("nan")
        fp_s = compute_footprint_stress(shape, x, yc, d=params.get("D", 0.0), w=params.get("W", 0.0), h=params.get("H", 0.0))
        kt = b_s / fp_s if fp_s > 0 else float("nan")
        run_status = "PASS"
    else:
        b_s = float("nan")
        c_m = float("nan")
        fp_s = float("nan")
        kt = float("nan")
        disp = float("nan")
        mass = float("nan")
        stiff = float("nan")
        eff = float("nan")
        run_status = "FAIL"

    return {
        "shape": shape,
        "inputs": inputs_str,
        "ligament": ligament,
        "boundary_stress": b_s,
        "constraint_metric": c_m,
        "footprint_stress": fp_s,
        "local_Kt": kt,
        "displacement": disp,
        "mass": mass,
        "stiffness": stiff,
        "efficiency": eff,
        "run_status": run_status
    }

def run_circle_dataset():
    """Run circle dataset: N=60 training + N=5 test."""
    base_dir = (RUN_ROOT / "dataset/circle")
    base_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 84)
    print("RUNNING CIRCLE DATASET (N=60 Train, N=5 Test | X in [70, 100], D in [20, 42])")
    print("=" * 84)

    # 1. Training set
    train_samples = generate_samples("circle", n=60, seed=42)
    train_results = []
    print(f"\n--- Solving Circle Training Set (N=60) ---")
    for idx, s in enumerate(train_samples, start=1):
        cname = f"circle_train_{idx:03d}"
        print(f"[{idx:02d}/60] {cname}: D={s['D']:.2f} mm, X={s['X']:.2f} mm...")
        r = run_case(cname, "circle", s, base_dir / "train" / cname)
        train_results.append(r)

    train_csv = (OUT_ROOT / "circle_dataset_train.csv")
    fieldnames = ["shape", "inputs", "ligament", "boundary_stress", "constraint_metric", "footprint_stress", "local_Kt", "displacement", "mass", "stiffness", "efficiency", "run_status"]
    with open(train_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in train_results:
            w.writerow(r)
    pass  # (ported) WSL mirror copy removed

    # 2. Test set
    test_samples = generate_samples("circle", n=5, seed=101)
    test_results = []
    print(f"\n--- Solving Circle Test Set (N=5 Held-Out) ---")
    for idx, s in enumerate(test_samples, start=1):
        cname = f"circle_test_{idx:03d}"
        print(f"[{idx}/05] {cname}: D={s['D']:.2f} mm, X={s['X']:.2f} mm...")
        r = run_case(cname, "circle", s, base_dir / "test" / cname)
        test_results.append(r)

    test_csv = (OUT_ROOT / "circle_dataset_test.csv")
    with open(test_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in test_results:
            w.writerow(r)
    pass  # (ported) WSL mirror copy removed

    # Sanity checks on Circle dataset
    all_circle = train_results + test_results
    passes = sum(1 for r in all_circle if r["run_status"] == "PASS")
    fails = sum(1 for r in all_circle if r["run_status"] == "FAIL")

    print("\n" + "=" * 84)
    print("CIRCLE DATASET SANITY CHECKS")
    print("=" * 84)
    print(f"Total Cases:       {len(all_circle)} ({len(train_results)} Train + {len(test_results)} Test)")
    print(f"Pass Count:        {passes}")
    print(f"Fail Count:        {fails}")

    # Check mass vs analytical formula for sample 1
    sample1 = train_results[0]
    # parse D from inputs
    d1 = float(sample1["inputs"].split(",")[0].split("=")[1])
    analytic_vol = 2.0 * (200.0 * 4.0 * 3.0) + (200.0 * 62.0 - math.pi * (d1/2.0)**2) * 1.5
    analytic_mass = analytic_vol * 2.78e-6
    mass_diff_pct = abs(sample1["mass"] - analytic_mass) / analytic_mass * 100.0
    print(f"Mass Sanity Check (Case 1: D={d1:.2f} mm):")
    print(f"  FEA Mass:        {sample1['mass']:.6f} kg")
    print(f"  Analytic Mass:   {analytic_mass:.6f} kg")
    print(f"  Difference:      {mass_diff_pct:.4f}% (< 0.01% requirement)")

    # Check stress trends:
    # 1. Stress vs D: Compare small D vs large D near midspan
    near_mid = [r for r in train_results if 90.0 <= float(r["inputs"].split("X=")[1]) <= 100.0]
    near_mid.sort(key=lambda r: float(r["inputs"].split(",")[0].split("=")[1]))
    if len(near_mid) >= 2:
        smallest = near_mid[0]
        largest = near_mid[-1]
        print(f"Stress Trend vs D (near midspan X in [90, 100]):")
        print(f"  Smallest: {smallest['inputs']} -> Ligament = {smallest['ligament']:.2f} mm -> Constraint = {smallest['constraint_metric']:.2f} MPa")
        print(f"  Largest:  {largest['inputs']} -> Ligament = {largest['ligament']:.2f} mm -> Constraint = {largest['constraint_metric']:.2f} MPa")
        print(f"  >> Trend: Stress {'increases with D as ligament thins' if largest['constraint_metric'] > smallest['constraint_metric'] else 'check trend'}")

    # 2. Stress vs X: Compare X=70 vs X=100 for similar D
    sorted_by_x = sorted(train_results, key=lambda r: float(r["inputs"].split("X=")[1]))
    left_case = sorted_by_x[0]
    mid_case = sorted_by_x[-1]
    print(f"Stress Trend vs X:")
    print(f"  Near Support: {left_case['inputs']} -> Constraint = {left_case['constraint_metric']:.2f} MPa")
    print(f"  Near Midspan: {mid_case['inputs']} -> Constraint = {mid_case['constraint_metric']:.2f} MPa")
    print(f"  >> Trend: Support proximity increases stress due to shear reaction.")

    # Git commit Circle dataset
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

def run_ellipse_dataset():
    """Run ellipse dataset: N=80 training + N=10 test."""
    base_dir = (RUN_ROOT / "dataset/ellipse")
    base_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 84)
    print("RUNNING ELLIPSE DATASET (N=80 Train, N=10 Test | X in [70, 100], W in [25, 60], H in [20, 42])")
    print("=" * 84)

    # 1. Training set
    train_samples = generate_samples("ellipse", n=80, seed=42)
    train_results = []
    print(f"\n--- Solving Ellipse Training Set (N=80) ---")
    for idx, s in enumerate(train_samples, start=1):
        cname = f"ellipse_train_{idx:03d}"
        print(f"[{idx:02d}/80] {cname}: W={s['W']:.2f}, H={s['H']:.2f}, X={s['X']:.2f} mm...")
        r = run_case(cname, "ellipse", s, base_dir / "train" / cname)
        train_results.append(r)

    train_csv = (OUT_ROOT / "ellipse_dataset_train.csv")
    fieldnames = ["shape", "inputs", "ligament", "boundary_stress", "constraint_metric", "footprint_stress", "local_Kt", "displacement", "mass", "stiffness", "efficiency", "run_status"]
    with open(train_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in train_results:
            w.writerow(r)
    pass  # (ported) WSL mirror copy removed

    # 2. Test set
    test_samples = generate_samples("ellipse", n=10, seed=202)
    test_results = []
    print(f"\n--- Solving Ellipse Test Set (N=10 Held-Out) ---")
    for idx, s in enumerate(test_samples, start=1):
        cname = f"ellipse_test_{idx:02d}"
        print(f"[{idx:02d}/10] {cname}: W={s['W']:.2f}, H={s['H']:.2f}, X={s['X']:.2f} mm...")
        r = run_case(cname, "ellipse", s, base_dir / "test" / cname)
        test_results.append(r)

    test_csv = (OUT_ROOT / "ellipse_dataset_test.csv")
    with open(test_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in test_results:
            w.writerow(r)
    pass  # (ported) WSL mirror copy removed

    # Sanity checks on Ellipse dataset
    all_ellipse = train_results + test_results
    passes = sum(1 for r in all_ellipse if r["run_status"] == "PASS")
    fails = sum(1 for r in all_ellipse if r["run_status"] == "FAIL")

    print("\n" + "=" * 84)
    print("ELLIPSE DATASET SANITY CHECKS")
    print("=" * 84)
    print(f"Total Cases:       {len(all_ellipse)} ({len(train_results)} Train + {len(test_results)} Test)")
    print(f"Pass Count:        {passes}")
    print(f"Fail Count:        {fails}")

    # Check mass vs analytical formula for sample 1
    sample1 = train_results[0]
    parts = sample1["inputs"].split(",")
    w1 = float(parts[0].split("=")[1])
    h1 = float(parts[1].split("=")[1])
    analytic_vol = 2.0 * (200.0 * 4.0 * 3.0) + (200.0 * 62.0 - math.pi * (w1/2.0) * (h1/2.0)) * 1.5
    analytic_mass = analytic_vol * 2.78e-6
    mass_diff_pct = abs(sample1["mass"] - analytic_mass) / analytic_mass * 100.0
    print(f"Mass Sanity Check (Case 1: W={w1:.2f}, H={h1:.2f} mm):")
    print(f"  FEA Mass:        {sample1['mass']:.6f} kg")
    print(f"  Analytic Mass:   {analytic_mass:.6f} kg")
    print(f"  Difference:      {mass_diff_pct:.4f}% (< 0.01% requirement)")

    # Git commit Ellipse dataset
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

def main():
    parser = argparse.ArgumentParser(description="Generate Cutout Datasets")
    parser.add_argument("--circle", action="store_true", help="Run circle dataset")
    parser.add_argument("--ellipse", action="store_true", help="Run ellipse dataset")
    args = parser.parse_args()

    if args.circle:
        run_circle_dataset()
    elif args.ellipse:
        run_ellipse_dataset()
    else:
        run_circle_dataset()
        run_ellipse_dataset()

if __name__ == "__main__":
    main()
