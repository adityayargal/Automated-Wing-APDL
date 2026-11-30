from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import csv
import math
import subprocess
from pathlib import Path
from typing import List, Dict, Any
import matplotlib.pyplot as plt

from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch
pass  # (ported) auto git commit removed

def run_step3():
    base_dir = (RUN_ROOT / "step3_sweep")
    base_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 84)
    print("STEP 3: POSITION SWEEP (D in {20, 30, 45} mm, X = 45 to 155 in steps of 10 mm)")
    print("Calibrated Load q = 94.51 N/mm | Flanges ON (h_flange=4, t_flange=3)")
    print("=" * 84)

    diameters = [20.0, 30.0, 45.0]
    x_positions = list(range(45, 156, 10))  # 45, 55, ..., 155 (12 positions)

    total_cases = len(diameters) * len(x_positions)
    results: List[Dict[str, Any]] = []

    case_count = 0
    for d in diameters:
        for x in x_positions:
            case_count += 1
            case_name = f"circle_D{int(d)}_X{int(x)}"
            workdir = base_dir / case_name
            workdir.mkdir(parents=True, exist_ok=True)

            print(f"[{case_count:02d}/{total_cases}] Solving D = {d:.0f} mm, X = {x:.0f} mm...")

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
                            parts = line.strip().split()
                            if len(parts) >= 2:
                                try:
                                    parsed[parts[0]] = float(parts[1])
                                except ValueError:
                                    pass
                    if "displacement" in parsed and "constraint_metric" in parsed:
                        print(f"  -> Resuming from existing results.")
                        disp = parsed["displacement"]
                        mass = parsed["mass"]
                        b_s = parsed["boundary_stress"]
                        c_m = parsed["constraint_metric"]
                        tot_load = 94.51 * 200.0
                        stiff = tot_load / disp if disp > 0 else float("nan")
                        eff = stiff / mass if mass > 0 else float("nan")
                        results.append({
                            "D": d, "X": float(x),
                            "boundary_stress": b_s,
                            "constraint_metric": c_m,
                            "displacement": disp,
                            "mass": mass,
                            "stiffness": stiff,
                            "efficiency": eff,
                            "status": "PASS"
                        })
                        continue

            cfg = WebModelConfig(
                cut_shp=1,
                cut_x=float(x),
                cut_d=d,
                load_val=94.51,
                flanges=True
            )
            apdl = generate_web_apdl(cfg, title=f"SWEEP: D={d} X={x}")
            res = run_ansys_batch(apdl, workdir, jobname=case_name, timeout_sec=60)

            if res.success:
                b_s = res.results.get("boundary_stress", 0.0)
                c_m = res.results.get("constraint_metric", 0.0)
                disp = res.results.get("displacement", 0.0)
                mass = res.results.get("mass", 0.0)
                tot_load = 94.51 * 200.0
                stiff = tot_load / disp if disp > 0 else float("nan")
                eff = stiff / mass if mass > 0 else float("nan")
                status = "PASS"
            else:
                b_s = float("nan")
                c_m = float("nan")
                disp = float("nan")
                mass = float("nan")
                stiff = float("nan")
                eff = float("nan")
                status = "FAIL"
                print(f"  [ERROR] Case {case_name} failed: {res.error_message}")

            results.append({
                "D": d, "X": float(x),
                "boundary_stress": b_s,
                "constraint_metric": c_m,
                "displacement": disp,
                "mass": mass,
                "stiffness": stiff,
                "efficiency": eff,
                "status": status
            })

    # Save summary CSV
    csv_path = base_dir / "position_sweep.csv"
    fieldnames = ["D", "X", "boundary_stress", "constraint_metric", "displacement", "mass", "stiffness", "efficiency", "status"]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow(r)

    mirror(str(csv_path), OUT_ROOT / "position_sweep.csv")
    print(f"\nPosition sweep data saved to:\n  {csv_path}\n  <repo>/outputs/position_sweep.csv")

    # Generate 2-panel plot
    print("\nGenerating position sweep plots...")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 9), sharex=True)
    fig.suptitle("Position Sweep (X = 45 to 155 mm) at Calibrated Load q = 94.51 N/mm (Flanges ON)",
                 fontsize=13, fontweight='bold')

    colors = {20.0: '#1f77b4', 30.0: '#2ca02c', 45.0: '#d62728'}
    markers = {20.0: 'o', 30.0: 's', 45.0: '^'}

    for d in diameters:
        d_rows = [r for r in results if r["D"] == d and r["status"] == "PASS"]
        xs = [r["X"] for r in d_rows]
        cms = [r["constraint_metric"] for r in d_rows]
        disps = [r["displacement"] for r in d_rows]

        # Panel 1: Constraint Metric vs X
        ax1.plot(xs, cms, label=f"Circle D = {int(d)} mm", color=colors[d],
                 marker=markers[d], linewidth=2.0, markersize=6)

        # Panel 2: Displacement vs X
        ax2.plot(xs, disps, label=f"Circle D = {int(d)} mm", color=colors[d],
                 marker=markers[d], linewidth=2.0, markersize=6)

    # 230 MPa allowable stress line
    ax1.axhline(230.0, color='red', linestyle='--', linewidth=1.8, label="Stress Limit (230 MPa)")
    ax1.set_ylabel("Constraint Metric $\\sigma_{vm}$ (MPa)", fontsize=11, fontweight='semibold')
    ax1.set_title("Constraint Metric Stress vs. Cutout Position X", fontsize=11, fontweight='semibold')
    ax1.grid(True, linestyle=':', alpha=0.6)
    ax1.legend(loc='upper center', framealpha=0.9, ncol=4)
    ax1.set_ylim(bottom=0)

    # Panel 2 labels
    ax2.set_xlabel("Cutout Center X Position (mm)", fontsize=11, fontweight='semibold')
    ax2.set_ylabel("Max Displacement $U_{max}$ (mm)", fontsize=11, fontweight='semibold')
    ax2.set_title("Displacement vs. Cutout Position X", fontsize=11, fontweight='semibold')
    ax2.grid(True, linestyle=':', alpha=0.6)
    ax2.legend(loc='lower center', framealpha=0.9, ncol=3)

    plt.tight_layout()
    fig_win = base_dir / "position_sweep_plot.png"
    fig_proj = (OUT_ROOT / "position_sweep_plot.png")
    plt.savefig(fig_win, dpi=200)
    plt.savefig(fig_proj, dpi=200)
    plt.close()
    print(f"Plot saved to:\n  {fig_win}\n  {fig_proj}")

    # Print summary table
    print("\n" + "=" * 92)
    print("POSITION SWEEP RESULTS TABLE (q = 94.51 N/mm, Flanges ON)")
    print("=" * 92)
    print(f"{'D (mm)':<8} {'X (mm)':<8} {'Boundary (MPa)':<16} {'Constraint (MPa)':<18} {'Disp (mm)':<12} {'Mass (kg)':<10} {'Feasible (<=230)?':<18}")
    print("-" * 92)
    for r in results:
        feas = "YES" if r["constraint_metric"] <= 230.0 else "NO (Overstress)"
        print(f"{r['D']:<8.0f} {r['X']:<8.0f} {r['boundary_stress']:<16.2f} {r['constraint_metric']:<18.2f} {r['displacement']:<12.4f} {r['mass']:<10.5f} {feas:<18}")
    print("=" * 92)

    # Mirror and Git commit Step 3
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

if __name__ == "__main__":
    run_step3()
