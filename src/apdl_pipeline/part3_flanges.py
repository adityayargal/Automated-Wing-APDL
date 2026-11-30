from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import csv
import subprocess
from pathlib import Path

from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch
pass  # (ported) auto git commit removed

def run_part3():
    base_dir = (RUN_ROOT / "part3_flanges")
    base_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 84)
    print("PART 3: OPTIONAL FLANGE VARIANT EVALUATION (q = 70 N/mm)")
    print("=" * 84)

    cases = [
        {
            "name": "baseline_flanges_off",
            "desc": "Baseline (Flanges OFF)",
            "cfg": WebModelConfig(cut_shp=0, load_val=70.0, flanges=False)
        },
        {
            "name": "baseline_flanges_on",
            "desc": "Baseline (Flanges ON)",
            "cfg": WebModelConfig(cut_shp=0, load_val=70.0, flanges=True)
        },
        {
            "name": "circle_d45_flanges_off",
            "desc": "Circle D=45 X=100 (Flanges OFF)",
            "cfg": WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=45.0, load_val=70.0, flanges=False)
        },
        {
            "name": "circle_d45_flanges_on",
            "desc": "Circle D=45 X=100 (Flanges ON)",
            "cfg": WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=45.0, load_val=70.0, flanges=True)
        }
    ]

    results = []

    for idx, c in enumerate(cases, start=1):
        case_name = c["name"]
        workdir = base_dir / case_name
        workdir.mkdir(parents=True, exist_ok=True)

        print(f"\n[{idx}/4] Running {c['desc']}...")
        cfg = c["cfg"]
        apdl = generate_web_apdl(cfg, title=f"PART 3: {c['desc']}")

        res = run_ansys_batch(apdl, workdir, jobname=case_name, timeout_sec=60)
        if not res.success:
            print(f"  [ERROR] Execution failed! {res.error_message}")
            print(f"  .err Tail:\n{res.err_tail}")
            continue

        mass = res.results.get("mass", 0.0)
        disp = res.results.get("displacement", 0.0)
        c_metric = res.results.get("constraint_metric", 0.0)
        c_node = int(res.results.get("constraint_node", 0))
        c_x = res.results.get("constraint_node_x", 0.0)
        c_y = res.results.get("constraint_node_y", 0.0)
        b_stress = res.results.get("boundary_stress", 0.0)
        err_tail = res.err_tail if res.err_tail else "CLEAN (0 errors)"

        print(f"  Mass:                    {mass:.6f} kg")
        print(f"  Displacement:            {disp:.6f} mm")
        print(f"  Constraint Metric:       {c_metric:.4f} MPa")
        print(f"  Constraint Node Location: Node {c_node} at (x = {c_x:.2f} mm, y = {c_y:.2f} mm)")
        print(f"  Cutout Boundary Stress:  {b_stress:.4f} MPa" if cfg.cut_shp != 0 else "  Cutout Boundary Stress:  N/A (Solid)")
        print(f"  .err Tail:\n{err_tail}")

        results.append({
            "name": c["name"],
            "desc": c["desc"],
            "flanges": "ON" if cfg.flanges else "OFF",
            "cutout": "D=45" if cfg.cut_shp == 1 else "Solid",
            "mass": mass,
            "disp": disp,
            "c_metric": c_metric,
            "c_node": c_node,
            "c_x": c_x,
            "c_y": c_y,
            "b_stress": b_stress if cfg.cut_shp != 0 else float("nan"),
            "err_tail": err_tail
        })

    # Summary table
    print("\n" + "=" * 105)
    print("PART 3 FLANGE VARIANT COMPARISON TABLE (q = 70 N/mm)")
    print("=" * 105)
    print(f"{'Case Description':<30} {'Flanges':<9} {'Mass (kg)':<11} {'Disp (mm)':<11} {'Constraint (MPa)':<18} {'Gov Node (x, y)':<20} {'Cutout Boundary':<16}")
    print("-" * 118)
    for r in results:
        node_loc = f"Node {r['c_node']} ({r['c_x']:.1f}, {r['c_y']:.1f})"
        b_str = f"{r['b_stress']:.2f} MPa" if r['cutout'] != "Solid" else "N/A (Solid)"
        print(f"{r['desc']:<30} {r['flanges']:<9} {r['mass']:<11.5f} {r['disp']:<11.5f} {r['c_metric']:<18.2f} {node_loc:<20} {b_str:<16}")
    print("=" * 105)

    # Save summary CSV
    csv_path = base_dir / "flange_comparison.csv"
    with open(csv_path, "w", newline="") as f:
        fieldnames = ["desc", "flanges", "cutout", "mass", "disp", "c_metric", "c_node", "c_x", "c_y", "b_stress"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r[k] for k in fieldnames})

    mirror(str(csv_path), OUT_ROOT / "flange_comparison.csv")

    # Git commit Part 3
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

if __name__ == "__main__":
    run_part3()
