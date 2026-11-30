from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import csv
import subprocess
import sys
from pathlib import Path
from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch
from apdl_pipeline.stage_e1 import get_baseline_footprint_stress

def run_stage_e2():
    workdir = (RUN_ROOT / "stage_e2")
    workdir.mkdir(parents=True, exist_ok=True)

    diameters = [10.0, 15.0, 20.0, 30.0, 40.0, 45.0]
    baseline_mass = 0.058380
    total_load = 8000.0  # N (40 N/mm * 200 mm)

    base_nodal_txt = (RUN_ROOT / "stage_e3/baseline_nodal_stress.txt")
    if not base_nodal_txt.exists():
        base_nodal_txt = (OUT_ROOT / "baseline_nodal_stress.txt")

    print("=" * 70)
    print("STAGE E2: CIRCLE SIZE SWEEP (D = 10, 15, 20, 30, 40, 45 mm)")
    print("=" * 70)

    rows = []
    for d in diameters:
        case_dir = workdir / f"D_{int(d)}"
        cfg = WebModelConfig(
            cut_shp=1,
            cut_x=100.0,
            cut_d=d,
            esize_glb=2.0,
            esize_cut=max(0.5, d / 30.0),
            load_val=40.0
        )
        apdl = generate_web_apdl(cfg, title=f"STAGE E2: SWEEP D={d} mm")
        jobname = f"circle_d_{int(d)}"

        print(f"Solving D = {d:.1f} mm...")
        res = run_ansys_batch(apdl, case_dir, jobname=jobname)
        if not res.success:
            raise RuntimeError(f"Sweep for D={d} failed: {res.error_message}")

        mass = res.results.get("mass", 0.0)
        b_stress = res.results.get("boundary_stress", 0.0)
        c_metric = res.results.get("constraint_metric", 0.0)
        disp = res.results.get("displacement", 0.0)

        fp_stress = get_baseline_footprint_stress(base_nodal_txt, xc=100.0, yc=35.0, radius=d / 2.0)
        kt_local = b_stress / fp_stress if fp_stress > 0 else 0.0

        stiffness = (cfg.load_val * cfg.l_web) / disp if disp > 0 else 0.0
        efficiency = stiffness / mass if mass > 0 else 0.0
        mass_saved = (baseline_mass - mass) / baseline_mass * 100.0

        rows.append({
            "D": d,
            "mass": mass,
            "boundary_stress": b_stress,
            "footprint_stress": fp_stress,
            "kt_local": kt_local,
            "constraint_metric": c_metric,
            "displacement": disp,
            "stiffness": stiffness,
            "efficiency": efficiency,
            "mass_saved_pct": mass_saved
        })

    # Write CSV
    csv_path_wsl = workdir / "circle_sweep.csv"
    fieldnames = [
        "D", "mass", "boundary_stress", "footprint_stress", "kt_local",
        "constraint_metric", "displacement", "stiffness", "efficiency", "mass_saved_pct"
    ]
    with open(csv_path_wsl, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nCSV written to: {csv_path_wsl}")
    mirror(str(csv_path_wsl), OUT_ROOT / "circle_sweep.csv")

    # Print summary table
    print("\n" + "=" * 115)
    print(f"{'D':<5} {'Mass (kg)':<11} {'Bound(MPa)':<12} {'Foot(MPa)':<11} {'Kt_loc':<8} {'Constraint(MPa)':<17} {'Disp(mm)':<10} {'Stiff(N/mm)':<13} {'Eff(N/mm/kg)':<14} {'Saved%':<8}")
    print("-" * 115)
    for r in rows:
        print(f"{r['D']:<5.1f} {r['mass']:<11.6f} {r['boundary_stress']:<12.4f} {r['footprint_stress']:<11.4f} {r['kt_local']:<8.4f} {r['constraint_metric']:<17.4f} {r['displacement']:<10.4f} {r['stiffness']:<13.1f} {r['efficiency']:<14.1f} {r['mass_saved_pct']:<8.2f}%")
    print("=" * 115)

    # Generate enhanced 2x3 plot
    plot_script = """
import csv
import matplotlib.pyplot as plt

csv_file = 'circle_sweep.csv'
d_vals, masses, b_stresses, fp_stresses, kt_locals, c_metrics, disps, stiffnesses, efficiencies = [], [], [], [], [], [], [], [], []

with open(csv_file, 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        d_vals.append(float(row['D']))
        masses.append(float(row['mass']) * 1000.0) # g
        b_stresses.append(float(row['boundary_stress']))
        fp_stresses.append(float(row['footprint_stress']))
        kt_locals.append(float(row['kt_local']))
        c_metrics.append(float(row['constraint_metric']))
        disps.append(float(row['displacement']))
        stiffnesses.append(float(row['stiffness']) / 1000.0) # kN/mm
        efficiencies.append(float(row['efficiency']) / 1000.0) # kN/mm/kg

fig, axs = plt.subplots(2, 3, figsize=(16, 9))
fig.suptitle('Circular Cutout Sweep: Structural, Stress & Efficiency Analysis', fontsize=14, fontweight='bold')

# 1. Mass
axs[0, 0].plot(d_vals, masses, 'o-', color='#1f77b4', linewidth=2, markersize=6)
axs[0, 0].set_xlabel('Diameter D (mm)', fontweight='semibold')
axs[0, 0].set_ylabel('Web Mass (g)', fontweight='semibold')
axs[0, 0].set_title('1. Mass vs Cutout Diameter')
axs[0, 0].grid(True, linestyle='--', alpha=0.6)

# 2. Boundary & Footprint Stress
axs[0, 1].plot(d_vals, b_stresses, 's-', color='#d62728', linewidth=2, label='Cutout Boundary Stress')
axs[0, 1].plot(d_vals, fp_stresses, 'o--', color='#ff7f0e', linewidth=1.5, label='Baseline Footprint Stress')
axs[0, 1].set_xlabel('Diameter D (mm)', fontweight='semibold')
axs[0, 1].set_ylabel('Stress (MPa)', fontweight='semibold')
axs[0, 1].set_title('2. Boundary vs Footprint Stress')
axs[0, 1].legend()
axs[0, 1].grid(True, linestyle='--', alpha=0.6)

# 3. Local Kt
axs[0, 2].plot(d_vals, kt_locals, 'd-', color='#9467bd', linewidth=2, markersize=6)
axs[0, 2].set_xlabel('Diameter D (mm)', fontweight='semibold')
axs[0, 2].set_ylabel('Local Kt (Boundary / Footprint)', fontweight='semibold')
axs[0, 2].set_title('3. Local Stress Concentration Kt')
axs[0, 2].grid(True, linestyle='--', alpha=0.6)

# 4. Constraint Metric
axs[1, 0].plot(d_vals, c_metrics, '^-', color='#8c564b', linewidth=2, markersize=6, label='Constraint Metric')
axs[1, 0].axhline(230.0, color='red', linestyle=':', label='Design Limit Sy/1.5 (230 MPa)')
axs[1, 0].axhline(207.0, color='darkgreen', linestyle='--', label='90% Target (207 MPa)')
axs[1, 0].set_xlabel('Diameter D (mm)', fontweight='semibold')
axs[1, 0].set_ylabel('Constraint Stress (MPa)', fontweight='semibold')
axs[1, 0].set_title('4. Constraint Metric Stress vs D')
axs[1, 0].legend(loc='upper left', fontsize=9)
axs[1, 0].grid(True, linestyle='--', alpha=0.6)

# 5. Displacement & Stiffness
ax5 = axs[1, 1]
ax5.plot(d_vals, disps, 'v-', color='#2ca02c', linewidth=2, label='Displacement (mm)')
ax5.set_xlabel('Diameter D (mm)', fontweight='semibold')
ax5.set_ylabel('Max Displacement (mm)', color='#2ca02c', fontweight='semibold')
ax5.tick_params(axis='y', labelcolor='#2ca02c')
ax5_twin = ax5.twinx()
ax5_twin.plot(d_vals, stiffnesses, 'x-', color='#17becf', linewidth=2, label='Stiffness (kN/mm)')
ax5_twin.set_ylabel('Stiffness (kN/mm)', color='#17becf', fontweight='semibold')
ax5_twin.tick_params(axis='y', labelcolor='#17becf')
ax5.set_title('5. Displacement & Structural Stiffness')
ax5.grid(True, linestyle='--', alpha=0.6)

# 6. Structural Efficiency
axs[1, 2].plot(d_vals, efficiencies, 'p-', color='#e377c2', linewidth=2, markersize=7)
axs[1, 2].set_xlabel('Diameter D (mm)', fontweight='semibold')
axs[1, 2].set_ylabel('Efficiency (kN/mm / kg)', fontweight='semibold')
axs[1, 2].set_title('6. Structural Efficiency (Stiffness / Mass)')
axs[1, 2].grid(True, linestyle='--', alpha=0.6)

plt.tight_layout()
png_out = 'circle_sweep_plot.png'
plt.savefig(png_out, dpi=200)
print('Updated sweep plot saved to ' + png_out)
"""
    plot_script_path = workdir / "generate_plot.py"
    with open(plot_script_path, "w") as f:
        f.write(plot_script)

    print("Generating updated 6-panel sweep plot via Windows Python...")
    subprocess.run([sys.executable, "generate_plot.py"],
                   cwd=str(workdir), stdin=subprocess.DEVNULL, check=True)
    mirror(str(workdir / "circle_sweep_plot.png"), OUT_ROOT / "circle_sweep_plot.png")
    print("Plot mirrored to <repo>/outputs/circle_sweep_plot.png")

if __name__ == "__main__":
    run_stage_e2()
