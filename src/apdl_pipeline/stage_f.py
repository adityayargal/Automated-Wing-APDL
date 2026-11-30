from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import csv
import math
import subprocess
from pathlib import Path
from typing import Dict, Any, List

from apdl_pipeline.config import WebModelConfig, generate_web_apdl, is_valid_geometry
from apdl_pipeline.runner import run_ansys_batch
pass  # (ported) auto git commit removed

def run_stage_f():
    base_dir = (RUN_ROOT / "stage_f")
    base_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 84)
    print("STAGE F: CORNER CASES ROBUSTNESS & IMPOSSIBLE GEOMETRY (q = 70 N/mm)")
    print("=" * 84)

    # Define test cases:
    # 4 Circle corner cases: D in {20, 45} x X in {45, 155}
    # 8 Ellipse corner cases: W in {25, 60} x H in {20, 45} x X in {45, 155}
    # 1 Impossible geometry: Cutout larger than web (e.g. D = 80 mm > H = 70 mm)
    cases: List[Dict[str, Any]] = []

    # Circles
    for d in [20.0, 45.0]:
        for x in [45.0, 155.0]:
            cases.append({
                "name": f"circle_D{int(d)}_X{int(x)}",
                "shape": "circle",
                "D": d, "W": d, "H": d, "X": x,
                "cfg": WebModelConfig(cut_shp=1, cut_x=x, cut_d=d, load_val=70.0)
            })

    # Ellipses
    for w in [25.0, 60.0]:
        for h in [20.0, 45.0]:
            for x in [45.0, 155.0]:
                cases.append({
                    "name": f"ellipse_W{int(w)}_H{int(h)}_X{int(x)}",
                    "shape": "ellipse",
                    "D": 0.0, "W": w, "H": h, "X": x,
                    "cfg": WebModelConfig(cut_shp=2, cut_x=x, cut_w=w, cut_h=h, load_val=70.0)
                })

    # Impossible geometry case: Circle D = 80 mm > Web Height 70 mm
    cases.append({
        "name": "impossible_circle_D80_X100",
        "shape": "circle (impossible)",
        "D": 80.0, "W": 80.0, "H": 80.0, "X": 100.0,
        "cfg": WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=80.0, load_val=70.0)
    })

    results_table = []

    for idx, c in enumerate(cases, start=1):
        case_name = c["name"]
        workdir = base_dir / case_name
        workdir.mkdir(parents=True, exist_ok=True)
        print(f"\n[{idx}/{len(cases)}] Running {case_name} ({c['shape']})...")

        cfg = c["cfg"]
        valid, msg = is_valid_geometry(cfg)

        if not valid:
            print(f"  [GEOMETRY VALIDATION] {msg}")
            status = "FAIL"
            bound_s = float("nan")
            c_metric = float("nan")
            disp = float("nan")
            mass = float("nan")
            err_tail = f"Validation Error: {msg} (impossible geometry logged without crashing loop)"
            res = None
        else:
            apdl = generate_web_apdl(cfg, title=f"STAGE F: {case_name}")
            try:
                res = run_ansys_batch(apdl, workdir, jobname=case_name, timeout_sec=60)
            except Exception as e:
                print(f"  [CAUGHT EXCEPTION] {e}")
                res = None

            if res is not None and res.success:
                status = "PASS"
                bound_s = res.results.get("boundary_stress", 0.0)
                c_metric = res.results.get("constraint_metric", 0.0)
                disp = res.results.get("displacement", 0.0)
                mass = res.results.get("mass", 0.0)
                err_tail = res.err_tail if res.err_tail else "CLEAN (0 errors)"
            else:
                status = "FAIL"
                bound_s = float("nan")
                c_metric = float("nan")
                disp = float("nan")
                mass = float("nan")
                err_tail = res.err_tail if (res and res.err_tail) else (res.error_message if res else "Execution crashed")

        print(f"  Status:            {status}")
        print(f"  Boundary Stress:   {bound_s:.4f} MPa")
        print(f"  Constraint Metric: {c_metric:.4f} MPa")
        print(f"  Displacement:      {disp:.6f} mm")
        print(f"  Mass:              {mass:.6f} kg")
        print(f"  .err Tail:\n{err_tail.strip()}")

        results_table.append({
            "case_name": case_name,
            "shape": c["shape"],
            "D_or_W": c["W"],
            "H": c["H"],
            "X": c["X"],
            "boundary_stress": bound_s,
            "constraint_metric": c_metric,
            "displacement": disp,
            "mass": mass,
            "status": status,
            "err_tail": err_tail.strip()
        })

    # Write summary CSV
    csv_path = base_dir / "stage_f_results.csv"
    with open(csv_path, "w", newline="") as f:
        fieldnames = ["case_name", "shape", "D_or_W", "H", "X", "boundary_stress", "constraint_metric", "displacement", "mass", "status"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in results_table:
            row_clean = {k: row[k] for k in fieldnames}
            writer.writerow(row_clean)

    # Mirror CSV to project root
    mirror(str(csv_path), OUT_ROOT / "stage_f_results.csv")

    # Print summary table
    print("\n" + "=" * 98)
    print("STAGE F SUMMARY RESULTS TABLE (q = 70 N/mm)")
    print("=" * 98)
    print(f"{'Case Name':<28} {'Params (W,H,X)':<16} {'Boundary (MPa)':<16} {'Constraint (MPa)':<18} {'Disp (mm)':<12} {'Mass (kg)':<10} {'Status':<6}")
    print("-" * 108)
    for r in results_table:
        params_str = f"({r['D_or_W']:.0f}, {r['H']:.0f}, {r['X']:.0f})"
        b_str = f"{r['boundary_stress']:.2f}" if not math.isnan(r['boundary_stress']) else "N/A"
        c_str = f"{r['constraint_metric']:.2f}" if not math.isnan(r['constraint_metric']) else "N/A"
        d_str = f"{r['displacement']:.4f}" if not math.isnan(r['displacement']) else "N/A"
        m_str = f"{r['mass']:.5f}" if not math.isnan(r['mass']) else "N/A"
        print(f"{r['case_name']:<28} {params_str:<16} {b_str:<16} {c_str:<18} {d_str:<12} {m_str:<10} {r['status']:<6}")
    print("=" * 98)

    # Git commit Part 2
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

if __name__ == "__main__":
    run_stage_f()
