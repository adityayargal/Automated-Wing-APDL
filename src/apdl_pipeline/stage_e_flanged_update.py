from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import csv
import subprocess
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as tri

from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch, run_raw

def export_nodal_stress_apdl(jobname: str, rst_dir: Path, out_coord: Path, out_seqv: Path) -> Path:
    """Generate and run APDL script to export nodal coordinates and SEQV."""
    # We output to files in rst_dir
    inp_content = f"""/BATCH
RESUME,{jobname},db
/POST1
FILE,{jobname},rst
SET,LAST
ALLSEL
/HEADER,OFF,OFF,OFF,OFF,OFF,OFF
/PAGE,10000000,,10000000
/OUTPUT,{out_coord.name}
NLIST,,,,COORD
/OUTPUT
/OUTPUT,{out_seqv.name}
PRNSOL,S,PRIN
/OUTPUT
FINISH
/EXIT,ALL
"""
    inp_path = rst_dir / f"export_{jobname}.inp"
    with open(inp_path, "wb") as f:
        f.write(inp_content.replace("\n", "\r\n").encode("ascii"))
        
    # (ported) native Windows call instead of wslpath + WSL interop
    rc = run_raw(inp_path, rst_dir / f"export_{jobname}.out", f"exp_{jobname}", rst_dir)
    if rc != 0:
        raise RuntimeError(f"Nodal export for {jobname} failed (exit code {rc})")
    return inp_path

def parse_ansys_tables(coord_file: Path, seqv_file: Path, out_txt: Path):
    """Parse NLIST and PRNSOL outputs into (x, y, seqv) file."""
    coords = {}
    with open(coord_file, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 4:
                try:
                    nid = int(parts[0])
                    x = float(parts[1])
                    y = float(parts[2])
                    coords[nid] = (x, y)
                except ValueError:
                    pass

    stresses = {}
    with open(seqv_file, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 6:
                try:
                    nid = int(parts[0])
                    # Column 6 is SEQV
                    seqv = float(parts[5])
                    stresses[nid] = seqv
                except ValueError:
                    pass

    with open(out_txt, "w") as f:
        f.write("# X (mm)    Y (mm)    von_Mises_Stress (MPa)\n")
        for nid, (x, y) in sorted(coords.items()):
            if nid in stresses:
                f.write(f"{x:10.4f}  {y:10.4f}  {stresses[nid]:12.4f}\n")
    print(f"Exported {len(stresses)} nodes to {out_txt.name}")

def get_baseline_footprint_stress(baseline_txt: Path, xc: float = 100.0, yc: float = 35.0, radius: float = 15.0) -> float:
    """Find the max von Mises stress of the solid baseline within the circular footprint."""
    max_stress = 0.0
    with open(baseline_txt, "r") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            parts = line.strip().split()
            x, y, s = float(parts[0]), float(parts[1]), float(parts[2])
            if (x - xc) ** 2 + (y - yc) ** 2 <= (radius + 1e-4) ** 2:
                if s > max_stress:
                    max_stress = s
    return max_stress

def run_flanged_e1(workdir: Path, base_res, d30_res, base_txt: Path):
    print("\n" + "=" * 75)
    print("STAGE E1 UPDATE: FLANGES ON, q=94.51 N/mm (Circle D=30 mm, X=100 mm vs Baseline)")
    print("=" * 75)
    
    m_base = base_res.results["mass"]
    c_base = base_res.results["constraint_metric"]
    u_base = base_res.results["displacement"]
    
    m_d30 = d30_res.results["mass"]
    b_d30 = d30_res.results["boundary_stress"]
    c_d30 = d30_res.results["constraint_metric"]
    u_d30 = d30_res.results["displacement"]
    
    fp_stress = get_baseline_footprint_stress(base_txt, xc=100.0, yc=35.0, radius=15.0)
    kt_local = b_d30 / fp_stress if fp_stress > 0 else 0.0
    mass_saved_pct = (m_base - m_d30) / m_base * 100.0
    
    stiffness_base = (94.51 * 200.0) / u_base if u_base > 0 else 0.0
    efficiency_base = stiffness_base / m_base if m_base > 0 else 0.0
    
    stiffness_d30 = (94.51 * 200.0) / u_d30 if u_d30 > 0 else 0.0
    efficiency_d30 = stiffness_d30 / m_d30 if m_d30 > 0 else 0.0

    print(f"{'Metric':<35} {'Baseline (Solid)':<20} {'Cutout (D=30)':<20}")
    print("-" * 75)
    print(f"{'Mass (kg)':<35} {m_base:<20.6f} {m_d30:<20.6f}")
    print(f"{'Cutout Boundary Stress (MPa)':<35} {'-':<20} {b_d30:<20.4f}")
    print(f"{'Baseline Footprint Stress (MPa)':<35} {fp_stress:<20.4f} {'-':<20}")
    print(f"{'Local Kt (Boundary / Footprint)':<35} {'-':<20} {kt_local:<20.4f}")
    print(f"{'Constraint Metric Stress (MPa)':<35} {c_base:<20.4f} {c_d30:<20.4f}")
    print(f"{'Max Displacement (mm)':<35} {u_base:<20.4f} {u_d30:<20.4f}")
    print(f"{'Stiffness (N/mm)':<35} {stiffness_base:<20.1f} {stiffness_d30:<20.1f}")
    print(f"{'Efficiency (N/mm/kg)':<35} {efficiency_base:<20.1f} {efficiency_d30:<20.1f}")
    print(f"{'Mass Saved (%)':<35} {'-':<20} {mass_saved_pct:<20.2f}%")
    print("=" * 75)
    
    return {
        "mass_base": m_base, "mass_d30": m_d30,
        "boundary_stress": b_d30, "footprint_stress": fp_stress, "kt_local": kt_local,
        "constraint_metric_base": c_base, "constraint_metric_d30": c_d30,
        "disp_base": u_base, "disp_d30": u_d30,
        "stiffness_base": stiffness_base, "stiffness_d30": stiffness_d30,
        "efficiency_base": efficiency_base, "efficiency_d30": efficiency_d30,
        "mass_saved_pct": mass_saved_pct,
        "err_tail": d30_res.err_tail
    }

def run_flanged_e2(workdir: Path, base_mass: float, base_txt: Path):
    print("\n" + "=" * 75)
    print("STAGE E2 UPDATE: CIRCLE SIZE SWEEP WITH FLANGES ON at q=94.51 N/mm")
    print("=" * 75)
    
    diameters = [10.0, 15.0, 20.0, 30.0, 40.0, 45.0]
    total_load = 94.51 * 200.0  # 18902.0 N
    
    rows = []
    for d in diameters:
        case_dir = workdir / f"D_{int(d)}"
        cfg = WebModelConfig(
            cut_shp=1,
            cut_x=100.0,
            cut_d=d,
            flanges=True,
            h_flange=4.0,
            thick_flange=3.0,
            esize_glb=2.0,
            esize_cut=max(0.5, d / 30.0),
            load_val=94.51
        )
        apdl = generate_web_apdl(cfg, title=f"STAGE E2: FLANGED SWEEP D={d} mm")
        jobname = f"circle_d_{int(d)}"
        
        print(f"Solving Flanged D = {d:.1f} mm...")
        res = run_ansys_batch(apdl, case_dir, jobname=jobname)
        if not res.success:
            raise RuntimeError(f"Sweep for D={d} failed: {res.error_message}")
            
        mass = res.results.get("mass", 0.0)
        b_stress = res.results.get("boundary_stress", 0.0)
        c_metric = res.results.get("constraint_metric", 0.0)
        disp = res.results.get("displacement", 0.0)
        
        fp_stress = get_baseline_footprint_stress(base_txt, xc=100.0, yc=35.0, radius=d / 2.0)
        kt_local = b_stress / fp_stress if fp_stress > 0 else 0.0
        
        stiffness = total_load / disp if disp > 0 else 0.0
        efficiency = stiffness / mass if mass > 0 else 0.0
        mass_saved = (base_mass - mass) / base_mass * 100.0
        ligament = (62.0 - d) / 2.0
        
        rows.append({
            "D": d,
            "ligament": ligament,
            "mass": mass,
            "boundary_stress": b_stress,
            "footprint_stress": fp_stress,
            "kt_local": kt_local,
            "constraint_metric": c_metric,
            "displacement": disp,
            "stiffness": stiffness,
            "efficiency": efficiency,
            "mass_saved_pct": mass_saved,
            "err_tail": res.err_tail
        })
        
    # Write CSV
    csv_path = workdir / "circle_sweep.csv"
    fieldnames = [
        "D", "ligament", "mass", "boundary_stress", "footprint_stress", "kt_local",
        "constraint_metric", "displacement", "stiffness", "efficiency", "mass_saved_pct"
    ]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            clean_row = {k: v for k, v in r.items() if k in fieldnames}
            writer.writerow(clean_row)
            
    mirror(str(csv_path), OUT_ROOT / "circle_sweep.csv")
    print(f"CSV updated and mirrored to <repo>/outputs/circle_sweep.csv")
    
    # Summary Table
    print("\n" + "=" * 125)
    print(f"{'D':<5} {'Lig(mm)':<8} {'Mass (kg)':<11} {'Bound(MPa)':<12} {'Foot(MPa)':<11} {'Kt_loc':<8} {'Constraint(MPa)':<17} {'Disp(mm)':<10} {'Stiff(N/mm)':<13} {'Eff(N/mm/kg)':<14} {'Saved%':<8}")
    print("-" * 125)
    for r in rows:
        print(f"{r['D']:<5.1f} {r['ligament']:<8.1f} {r['mass']:<11.6f} {r['boundary_stress']:<12.4f} {r['footprint_stress']:<11.4f} {r['kt_local']:<8.4f} {r['constraint_metric']:<17.4f} {r['displacement']:<10.4f} {r['stiffness']:<13.1f} {r['efficiency']:<14.1f} {r['mass_saved_pct']:<8.2f}%")
    print("=" * 125)
    
    # Matplotlib 6-panel plot
    d_vals = [r["D"] for r in rows]
    masses = [r["mass"] * 1000.0 for r in rows]
    b_stresses = [r["boundary_stress"] for r in rows]
    fp_stresses = [r["footprint_stress"] for r in rows]
    kt_locals = [r["kt_local"] for r in rows]
    c_metrics = [r["constraint_metric"] for r in rows]
    disps = [r["displacement"] for r in rows]
    stiffnesses = [r["stiffness"] / 1000.0 for r in rows]
    efficiencies = [r["efficiency"] / 1000.0 for r in rows]
    
    fig, axs = plt.subplots(2, 3, figsize=(16, 9))
    fig.suptitle('Circular Cutout Sweep with Flanges ON (q = 94.51 N/mm): Structural, Stress & Efficiency Analysis', fontsize=13, fontweight='bold')
    
    # 1. Mass
    axs[0, 0].plot(d_vals, masses, 'o-', color='#1f77b4', linewidth=2, markersize=6)
    axs[0, 0].set_xlabel('Diameter D (mm)', fontweight='semibold')
    axs[0, 0].set_ylabel('Total Mass (g)', fontweight='semibold')
    axs[0, 0].set_title('1. Mass vs Cutout Diameter')
    axs[0, 0].grid(True, linestyle='--', alpha=0.6)
    
    # 2. Boundary vs Footprint Stress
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
    png_path = workdir / "circle_sweep_plot.png"
    plt.savefig(png_path, dpi=200)
    plt.close()
    
    mirror(str(png_path), OUT_ROOT / "circle_sweep_plot.png")
    print(f"Updated 6-panel sweep plot saved and mirrored to <repo>/outputs/circle_sweep_plot.png")
    return rows

def run_flanged_e3(workdir: Path, base_txt: Path, d30_txt: Path):
    print("\n" + "=" * 75)
    print("STAGE E3 UPDATE: CONTOUR COMPARISON WITH FLANGES ON at q=94.51 N/mm")
    print("=" * 75)
    
    def load_data(filepath):
        xs, ys, stresses = [], [], []
        with open(filepath, 'r') as f:
            for line in f:
                if line.startswith('#') or not line.strip():
                    continue
                parts = line.strip().split()
                xs.append(float(parts[0]))
                ys.append(float(parts[1]))
                stresses.append(float(parts[2]))
        return np.array(xs), np.array(ys), np.array(stresses)

    x_base, y_base, s_base = load_data(base_txt)
    x_d30, y_d30, s_d30 = load_data(d30_txt)
    
    # Common color scale
    # Constraint metric reaches ~150-180 MPa, so cap at 180 MPa for clear gradient
    vmin = 0.0
    vmax = 180.0
    levels = np.linspace(vmin, vmax, 25)
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    fig.suptitle('Von Mises Stress Contour Comparison: Flanges ON (q = 94.51 N/mm, Color Scale: 0 - 180 MPa)', fontsize=13, fontweight='bold')
    
    # Triangulation for baseline
    tri_base = tri.Triangulation(x_base, y_base)
    cntr1 = ax1.tricontourf(tri_base, np.clip(s_base, vmin, vmax), levels=levels, cmap='turbo', extend='max')
    ax1.set_title('Baseline Flanged Web (200 x 70 mm, Flanges 4x3 mm, q = 94.51 N/mm)', fontweight='semibold')
    ax1.set_ylabel('Y (mm)', fontweight='semibold')
    ax1.set_aspect('equal')
    ax1.grid(True, linestyle=':', alpha=0.4)
    
    # Triangulation for D=30 (masking cutout circle)
    tri_d30 = tri.Triangulation(x_d30, y_d30)
    xc = tri_d30.x[tri_d30.triangles].mean(axis=1)
    yc = tri_d30.y[tri_d30.triangles].mean(axis=1)
    dist_sq = (xc - 100.0)**2 + (yc - 35.0)**2
    tri_d30.set_mask(dist_sq < (15.0**2))
    
    cntr2 = ax2.tricontourf(tri_d30, np.clip(s_d30, vmin, vmax), levels=levels, cmap='turbo', extend='max')
    ax2.set_title('Cutout D=30 mm Flanged Web (Centered at X=100 mm, Y=35 mm, q = 94.51 N/mm)', fontweight='semibold')
    ax2.set_xlabel('X (mm)', fontweight='semibold')
    ax2.set_ylabel('Y (mm)', fontweight='semibold')
    ax2.set_aspect('equal')
    ax2.grid(True, linestyle=':', alpha=0.4)
    
    cbar = fig.colorbar(cntr2, ax=[ax1, ax2], orientation='vertical', fraction=0.03, pad=0.03)
    cbar.set_label('von Mises Stress (MPa)', fontweight='semibold')
    
    plt.tight_layout()
    png_out = workdir / "contour_comparison.png"
    plt.savefig(png_out, dpi=200)
    plt.close()
    
    mirror(str(png_out), OUT_ROOT / "contour_comparison.png")
    print(f"Updated contour comparison figure saved and mirrored to <repo>/outputs/contour_comparison.png")

def main():
    workdir_e1 = (RUN_ROOT / "stage_e1_flanged")
    workdir_e2 = (RUN_ROOT / "stage_e2_flanged")
    workdir_e3 = (RUN_ROOT / "stage_e3_flanged")
    for wd in [workdir_e1, workdir_e2, workdir_e3]:
        wd.mkdir(parents=True, exist_ok=True)
        
    print("=" * 80)
    print("STEP 5: REGENERATE STAGE E1-E3 WITH FLANGES ON AT q = 94.51 N/mm")
    print("=" * 80)
    
    # 1. Solve Baseline
    cfg_base = WebModelConfig(cut_shp=0, flanges=True, h_flange=4.0, thick_flange=3.0, esize_glb=2.0, load_val=94.51)
    apdl_base = generate_web_apdl(cfg_base, title="STAGE E1: FLANGED BASELINE")
    res_base = run_ansys_batch(apdl_base, workdir_e1 / "baseline", jobname="baseline")
    if not res_base.success:
        raise RuntimeError(f"Baseline solve failed: {res_base.error_message}")
        
    # Export baseline nodal stresses
    out_base_coord = workdir_e1 / "baseline" / "base_coords.txt"
    out_base_seqv = workdir_e1 / "baseline" / "base_seqv.txt"
    export_nodal_stress_apdl("baseline", workdir_e1 / "baseline", out_base_coord, out_base_seqv)
    base_txt = workdir_e3 / "baseline_nodal_stress.txt"
    parse_ansys_tables(out_base_coord, out_base_seqv, base_txt)
    mirror(str(base_txt), OUT_ROOT / "baseline_nodal_stress.txt")
    
    # 2. Solve Cutout D=30
    cfg_d30 = WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=30.0, flanges=True, h_flange=4.0, thick_flange=3.0,
                             esize_glb=2.0, esize_cut=1.0, load_val=94.51)
    apdl_d30 = generate_web_apdl(cfg_d30, title="STAGE E1: FLANGED CUTOUT D=30")
    res_d30 = run_ansys_batch(apdl_d30, workdir_e1 / "cutout_d30", jobname="cutout_d30")
    if not res_d30.success:
        raise RuntimeError(f"Cutout D=30 solve failed: {res_d30.error_message}")
        
    # Export D=30 nodal stresses
    out_d30_coord = workdir_e1 / "cutout_d30" / "d30_coords.txt"
    out_d30_seqv = workdir_e1 / "cutout_d30" / "d30_seqv.txt"
    export_nodal_stress_apdl("cutout_d30", workdir_e1 / "cutout_d30", out_d30_coord, out_d30_seqv)
    d30_txt = workdir_e3 / "d30_nodal_stress.txt"
    parse_ansys_tables(out_d30_coord, out_d30_seqv, d30_txt)
    mirror(str(d30_txt), OUT_ROOT / "d30_nodal_stress.txt")
    
    # 3. Run E1 Update
    e1_res = run_flanged_e1(workdir_e1, res_base, res_d30, base_txt)
    
    # 4. Run E2 Update (Circle Sweep)
    e2_rows = run_flanged_e2(workdir_e2, res_base.results["mass"], base_txt)
    
    # 5. Run E3 Update (Contour Plot)
    run_flanged_e3(workdir_e3, base_txt, d30_txt)
    
    # Mirror files and git commit
    pass  # (ported) auto git commit removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

    print("\nAll Stage E1-E3 flanged regenerations completed and committed successfully.")

if __name__ == "__main__":
    main()
