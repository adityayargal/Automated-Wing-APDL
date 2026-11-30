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

# Load baseline stress field for fast footprint stress query at q = 70 N/mm
_BASELINE_COORDS: Optional[np.ndarray] = None
_BASELINE_STRESS_Q70: Optional[np.ndarray] = None

def load_baseline_stress():
    """Load baseline nodal coordinates and scale stresses to q = 70 N/mm."""
    global _BASELINE_COORDS, _BASELINE_STRESS_Q70
    if _BASELINE_COORDS is not None:
        return

    txt_candidates = [
        (RUN_ROOT / "stage_e3/baseline_nodal_stress.txt"),
        (OUT_ROOT / "baseline_nodal_stress.txt")
    ]
    base_file = None
    for p in txt_candidates:
        if p.exists():
            base_file = p
            break

    if base_file is None:
        raise FileNotFoundError("Could not find baseline_nodal_stress.txt for footprint stress queries.")

    xs, ys, stresses = [], [], []
    with open(base_file, "r") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            parts = line.strip().split()
            xs.append(float(parts[0]))
            ys.append(float(parts[1]))
            # Scale from q = 40 to q = 70 N/mm
            stresses.append(float(parts[2]) * (70.0 / 40.0))

    _BASELINE_COORDS = np.column_stack((xs, ys))
    _BASELINE_STRESS_Q70 = np.array(stresses)

def compute_footprint_stress(shape: str, xc: float, yc: float, d: float = 0.0, w: float = 0.0, h: float = 0.0) -> float:
    """Find maximum baseline von Mises stress within cutout footprint."""
    load_baseline_stress()
    dx = _BASELINE_COORDS[:, 0] - xc
    dy = _BASELINE_COORDS[:, 1] - yc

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
        return float(np.max(_BASELINE_STRESS_Q70[mask]))
    return 0.0

def generate_lhs_samples(shape: str, n: int, seed: int = 42) -> List[Dict[str, float]]:
    """Generate Latin Hypercube samples for Circle (D, X) or Ellipse (W, H, X)."""
    sampler = qmc.LatinHypercube(d=2 if shape == "circle" else 3, seed=seed)
    sample = sampler.random(n=n)

    if shape == "circle":
        # D in [20, 45], X in [45, 155]
        l_bounds = [20.0, 45.0]
        u_bounds = [45.0, 155.0]
        scaled = qmc.scale(sample, l_bounds, u_bounds)
        return [{"D": float(row[0]), "X": float(row[1])} for row in scaled]
    elif shape == "ellipse":
        # W in [25, 60], H in [20, 45], X in [45, 155]
        l_bounds = [25.0, 20.0, 45.0]
        u_bounds = [60.0, 45.0, 155.0]
        scaled = qmc.scale(sample, l_bounds, u_bounds)
        return [{"W": float(row[0]), "H": float(row[1]), "X": float(row[2])} for row in scaled]
    else:
        raise ValueError(f"Unknown shape: {shape}")

def run_single_case(
    case_name: str,
    shape: str,
    inputs: Dict[str, float],
    workdir: Path,
    timeout_sec: int = 60
) -> Dict[str, Any]:
    """Execute a single FEA case with resumption, geometry validation, and metric derivation."""
    workdir.mkdir(parents=True, exist_ok=True)
    yc = 35.0  # Mid-height

    # Formulate inputs string
    if shape == "circle":
        d = inputs["D"]
        x = inputs["X"]
        inputs_str = f"D={d:.2f},X={x:.2f}"
        cfg = WebModelConfig(cut_shp=1, cut_x=x, cut_d=d, load_val=70.0)
    elif shape == "ellipse":
        w = inputs["W"]
        h = inputs["H"]
        x = inputs["X"]
        inputs_str = f"W={w:.2f},H={h:.2f},X={x:.2f}"
        cfg = WebModelConfig(cut_shp=2, cut_x=x, cut_w=w, cut_h=h, load_val=70.0)
    else:
        inputs_str = "Solid"
        cfg = WebModelConfig(cut_shp=0, load_val=70.0)

    # 1. Geometry Validation
    valid, v_msg = is_valid_geometry(cfg)
    if not valid:
        print(f"[{case_name}] Geometry Invalid: {v_msg} -> Logged as FAIL")
        return {
            "shape": shape,
            "inputs": inputs_str,
            "boundary_stress": float("nan"),
            "constraint_metric": float("nan"),
            "footprint_stress": float("nan"),
            "local_Kt": float("nan"),
            "displacement": float("nan"),
            "mass": float("nan"),
            "stiffness": float("nan"),
            "efficiency": float("nan"),
            "status": "FAIL",
            "err_tail": f"Validation Error: {v_msg}"
        }

    # 2. Resumption check: does valid results.txt already exist?
    res_txt = workdir / "results.txt"
    err_file = workdir / f"{case_name}.err"
    if res_txt.exists() and err_file.exists():
        # Check if .err has no errors
        with open(err_file, "r", errors="ignore") as ef:
            err_content = ef.read()
        if "*** ERROR ***" not in err_content:
            parsed = {}
            with open(res_txt, "r") as rf:
                for line in rf:
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        try:
                            parsed[parts[0]] = float(parts[1])
                        except ValueError:
                            pass
            if "displacement" in parsed and "mass" in parsed:
                print(f"[{case_name}] Found existing results. Skipping execution (resumed).")
                b_s = parsed.get("boundary_stress", 0.0)
                c_m = parsed.get("constraint_metric", 0.0)
                disp = parsed.get("displacement", 0.0)
                mass = parsed.get("mass", 0.0)
                fp_s = compute_footprint_stress(shape, x, yc, d=inputs.get("D", 0.0), w=inputs.get("W", 0.0), h=inputs.get("H", 0.0))
                kt = b_s / fp_s if fp_s > 0 else float("nan")
                total_load = cfg.load_val * cfg.l_web
                stiff = total_load / disp if disp > 0 else float("nan")
                eff = stiff / mass if mass > 0 else float("nan")
                return {
                    "shape": shape,
                    "inputs": inputs_str,
                    "boundary_stress": b_s,
                    "constraint_metric": c_m,
                    "footprint_stress": fp_s,
                    "local_Kt": kt,
                    "displacement": disp,
                    "mass": mass,
                    "stiffness": stiff,
                    "efficiency": eff,
                    "status": "PASS",
                    "err_tail": err_content.strip()
                }

    # 3. Clean stale .lock files and run APDL
    for ext in [".lock", ".err", ".out"]:
        stale = workdir / f"{case_name}{ext}"
        if stale.exists():
            try:
                stale.unlink()
            except Exception:
                pass

    apdl = generate_web_apdl(cfg, title=f"STAGE G: {case_name}")
    res = run_ansys_batch(apdl, workdir, jobname=case_name, timeout_sec=timeout_sec)

    if res.success:
        b_s = res.results.get("boundary_stress", 0.0)
        c_m = res.results.get("constraint_metric", 0.0)
        disp = res.results.get("displacement", 0.0)
        mass = res.results.get("mass", 0.0)
        fp_s = compute_footprint_stress(shape, x, yc, d=inputs.get("D", 0.0), w=inputs.get("W", 0.0), h=inputs.get("H", 0.0))
        kt = b_s / fp_s if fp_s > 0 else float("nan")
        total_load = cfg.load_val * cfg.l_web
        stiff = total_load / disp if disp > 0 else float("nan")
        eff = stiff / mass if mass > 0 else float("nan")
        status = "PASS"
        err_tail = res.err_tail if res.err_tail else "CLEAN (0 errors)"
    else:
        b_s = float("nan")
        c_m = float("nan")
        fp_s = float("nan")
        kt = float("nan")
        disp = float("nan")
        mass = float("nan")
        stiff = float("nan")
        eff = float("nan")
        status = "FAIL"
        err_tail = res.err_tail if res.err_tail else res.error_message

    return {
        "shape": shape,
        "inputs": inputs_str,
        "boundary_stress": b_s,
        "constraint_metric": c_m,
        "footprint_stress": fp_s,
        "local_Kt": kt,
        "displacement": disp,
        "mass": mass,
        "stiffness": stiff,
        "efficiency": eff,
        "status": status,
        "err_tail": err_tail.strip() if err_tail else ""
    }

def run_test_suite(base_dir: Path):
    """
    Run 5 test cases including circle D=30, X=100 (verifies linear scaling by 70/40 from E1)
    plus 1 impossible case (cutout larger than web).
    """
    print("=" * 84)
    print("STAGE G DRIVER: 5-CASE TEST SUITE + 1 IMPOSSIBLE CASE (q = 70 N/mm)")
    print("=" * 84)

    test_cases = [
        # Case 1: Benchmark D=30, X=100 (Must reproduce E1 scaled by 70/40: SVM ~ 100.1 MPa, Disp ~ 0.2576 mm)
        {"name": "test_case_1_d30_x100", "shape": "circle", "inputs": {"D": 30.0, "X": 100.0}},
        # Case 2: Circle LHS sample 1 (seed=42)
        {"name": "test_case_2_circle_lhs1", "shape": "circle", "inputs": {"D": 29.36, "X": 149.57}},
        # Case 3: Circle LHS sample 2 (seed=42)
        {"name": "test_case_3_circle_lhs2", "shape": "circle", "inputs": {"D": 43.46, "X": 93.22}},
        # Case 4: Ellipse LHS sample 1 (seed=42)
        {"name": "test_case_4_ellipse_lhs1", "shape": "ellipse", "inputs": {"W": 38.08, "H": 44.47, "X": 126.17}},
        # Case 5: Ellipse LHS sample 2 (seed=42)
        {"name": "test_case_5_ellipse_lhs2", "shape": "ellipse", "inputs": {"W": 57.50, "H": 26.24, "X": 79.52}},
        # Case 6: Impossible geometry (Circle D=80 > H=70)
        {"name": "test_case_6_impossible_d80", "shape": "circle", "inputs": {"D": 80.0, "X": 100.0}}
    ]

    results = []
    for idx, tc in enumerate(test_cases, start=1):
        print(f"\n--- Running Test [{idx}/{len(test_cases)}]: {tc['name']} ({tc['shape']}) ---")
        workdir = base_dir / tc["name"]
        res = run_single_case(tc["name"], tc["shape"], tc["inputs"], workdir)
        results.append(res)

        print(f"  Inputs:            {res['inputs']}")
        print(f"  Boundary Stress:   {res['boundary_stress']:.4f} MPa")
        print(f"  Constraint Metric: {res['constraint_metric']:.4f} MPa")
        print(f"  Footprint Stress:  {res['footprint_stress']:.4f} MPa")
        print(f"  Local Kt:          {res['local_Kt']:.4f}")
        print(f"  Displacement:      {res['displacement']:.6f} mm")
        print(f"  Mass:              {res['mass']:.6f} kg")
        print(f"  Stiffness:         {res['stiffness']:.2f} N/mm")
        print(f"  Efficiency:        {res['efficiency']:.2f} N/mm/kg")
        print(f"  Status:            {res['status']}")
        print(f"  .err Tail:\n{res['err_tail']}")

    # Write CSV
    csv_path = base_dir / "stage_g_test_results.csv"
    fieldnames = ["shape", "inputs", "boundary_stress", "constraint_metric", "footprint_stress", "local_Kt", "displacement", "mass", "stiffness", "efficiency", "status"]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r[k] for k in fieldnames})

    mirror(str(csv_path), OUT_ROOT / "stage_g_test_results.csv")

    # Print summary table
    print("\n" + "=" * 115)
    print("STAGE G TEST SUITE RESULTS SUMMARY")
    print("=" * 115)
    print(f"{'Shape':<9} {'Inputs':<24} {'Boundary (MPa)':<16} {'Constraint (MPa)':<18} {'Local Kt':<10} {'Disp (mm)':<11} {'Mass (kg)':<10} {'Status':<6}")
    print("-" * 115)
    for r in results:
        b_s = f"{r['boundary_stress']:.2f}" if not math.isnan(r['boundary_stress']) else "N/A"
        c_m = f"{r['constraint_metric']:.2f}" if not math.isnan(r['constraint_metric']) else "N/A"
        kt = f"{r['local_Kt']:.2f}" if not math.isnan(r['local_Kt']) else "N/A"
        disp = f"{r['displacement']:.4f}" if not math.isnan(r['displacement']) else "N/A"
        mass = f"{r['mass']:.5f}" if not math.isnan(r['mass']) else "N/A"
        print(f"{r['shape']:<9} {r['inputs']:<24} {b_s:<16} {c_m:<18} {kt:<10} {disp:<11} {mass:<10} {r['status']:<6}")
    print("=" * 115)

    # Check Case 1 against Stage E1 linear scaling
    d30_res = results[0]
    expected_b = 57.2007 * (70.0 / 40.0)  # ~100.1012 MPa
    expected_d = 0.147150 * (70.0 / 40.0)  # ~0.257513 mm
    b_diff = abs(d30_res['boundary_stress'] - expected_b)
    d_diff = abs(d30_res['displacement'] - expected_d)

    print(f"\n--- Benchmark Validation (Case 1: Circle D=30, X=100) ---")
    print(f"  Boundary Stress: {d30_res['boundary_stress']:.4f} MPa (Expected: {expected_b:.4f} MPa, Diff = {b_diff:.4f} MPa)")
    print(f"  Displacement:    {d30_res['displacement']:.6f} mm (Expected: {expected_d:.6f} mm, Diff = {d_diff:.6f} mm)")
    if b_diff < 0.1 and d_diff < 0.001:
        print("  >> PASSED: Replicated Stage E1 numbers scaled linearly by 70/40!")
    else:
        print("  >> WARNING: Discrepancy detected in benchmark validation.")

    # Git commit Part 4
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

def main():
    parser = argparse.ArgumentParser(description="Stage G Latin Hypercube FEA Driver")
    parser.add_argument("--shape", type=str, choices=["circle", "ellipse"], default="circle")
    parser.add_argument("--n", type=int, default=5, help="Number of samples to run")
    parser.add_argument("--seed", type=int, default=42, help="LHS random seed")
    parser.add_argument("--test", action="store_true", help="Run 5-case test suite + 1 impossible case")
    parser.add_argument("--workdir", type=str, default=str(RUN_ROOT / "stage_g"))
    args = parser.parse_args()

    base_dir = Path(args.workdir)
    base_dir.mkdir(parents=True, exist_ok=True)

    if args.test:
        run_test_suite(base_dir)
        return

    print("=" * 84)
    print(f"STAGE G: LATIN HYPERCUBE SAMPLING ({args.shape.upper()}, N={args.n}, seed={args.seed})")
    print("=" * 84)

    samples = generate_lhs_samples(args.shape, args.n, seed=args.seed)
    results = []

    for idx, s in enumerate(samples, start=1):
        case_name = f"{args.shape}_case_{idx:03d}"
        print(f"\n[{idx}/{len(samples)}] Running {case_name} with params {s}...")
        workdir = base_dir / case_name
        res = run_single_case(case_name, args.shape, s, workdir)
        results.append(res)

    csv_path = base_dir / f"stage_g_{args.shape}_results.csv"
    fieldnames = ["shape", "inputs", "boundary_stress", "constraint_metric", "footprint_stress", "local_Kt", "displacement", "mass", "stiffness", "efficiency", "status"]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r[k] for k in fieldnames})

    print(f"\nResults successfully written to {csv_path}")

if __name__ == "__main__":
    main()
