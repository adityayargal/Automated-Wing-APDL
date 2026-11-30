from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import math
import subprocess
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.tri as tri

from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch
pass  # (ported) auto git commit removed

def run_part1():
    base_dir = (RUN_ROOT / "part1_diagnosis")
    base_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 78)
    print("PART 1: DIAGNOSIS OF GOVERNING CONSTRAINT METRIC NODES (q = 70 N/mm)")
    print("=" * 78)

    # -------------------------------------------------------------
    # 1. Run Baseline at q = 70 N/mm
    # -------------------------------------------------------------
    print("\n--- Running Solid Baseline (q = 70 N/mm) ---")
    cfg_base = WebModelConfig(cut_shp=0, load_val=70.0)
    apdl_base = generate_web_apdl(cfg_base, title="PART 1: BASELINE SOLID WEB q=70")
    res_base = run_ansys_batch(apdl_base, base_dir / "baseline", jobname="baseline_q70")

    if not res_base.success:
        print(f"[ERROR] Baseline run failed! Error message: {res_base.error_message}")
        print(f"Tail of .err:\n{res_base.err_tail}")
        return

    b_node = int(res_base.results.get("constraint_node", 0))
    b_x = res_base.results.get("constraint_node_x", 0.0)
    b_y = res_base.results.get("constraint_node_y", 0.0)
    b_seqv = res_base.results.get("constraint_metric", 0.0)
    b_disp = res_base.results.get("displacement", 0.0)
    b_mass = res_base.results.get("mass", 0.0)

    print(f"Baseline Results:")
    print(f"  Governing Node:  {b_node}")
    print(f"  Coordinates:     (x = {b_x:.4f} mm, y = {b_y:.4f} mm)")
    print(f"  von Mises:       {b_seqv:.4f} MPa")
    print(f"  Cutout Boundary: N/A (Solid Web, no cutout)")
    print(f"  Max Disp:        {b_disp:.6f} mm")
    print(f"  Mass:            {b_mass:.6f} kg")
    print(f"  .err Tail:\n{res_base.err_tail if res_base.err_tail else 'CLEAN (0 errors)'}")

    # -------------------------------------------------------------
    # 2. Run Circle Cutouts: D = 30, 40, 45 mm (X = 100 mm, q = 70 N/mm)
    # -------------------------------------------------------------
    circle_diameters = [30.0, 40.0, 45.0]
    cutout_results = {}

    for d in circle_diameters:
        case_name = f"circle_d{int(d)}"
        workdir = base_dir / case_name
        workdir.mkdir(parents=True, exist_ok=True)
        print(f"\n--- Running Circle D = {d:.1f} mm (X = 100 mm, q = 70 N/mm) ---")

        cfg = WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=d, load_val=70.0)
        apdl = generate_web_apdl(cfg, title=f"PART 1: CIRCLE D={d} q=70")

        # For D=45, append nodal export commands for field plotting
        if d == 45.0:
            export_snippet = """
! Export full nodal solution for contour plotting
ALLSEL
/HEADER,OFF,OFF,OFF,OFF,OFF,OFF
/PAGE,10000000,,10000000
/OUTPUT,d45_coords,txt
NLIST,,,,COORD
/OUTPUT
/OUTPUT,d45_seqv,txt
PRNSOL,S,PRIN
/OUTPUT
"""
            apdl = apdl.replace("FINISH\n/EXIT,ALL", export_snippet + "\nFINISH\n/EXIT,ALL")

        res = run_ansys_batch(apdl, workdir, jobname=case_name)
        if not res.success:
            print(f"[ERROR] Run failed for D={d}! {res.error_message}")
            print(f"Tail of .err:\n{res.err_tail}")
            continue

        c_node = int(res.results.get("constraint_node", 0))
        c_x = res.results.get("constraint_node_x", 0.0)
        c_y = res.results.get("constraint_node_y", 0.0)
        c_seqv = res.results.get("constraint_metric", 0.0)
        bound_seqv = res.results.get("boundary_stress", 0.0)
        bound_node = int(res.results.get("boundary_node", 0))
        bound_x = res.results.get("boundary_node_x", 0.0)
        bound_y = res.results.get("boundary_node_y", 0.0)
        disp = res.results.get("displacement", 0.0)
        mass = res.results.get("mass", 0.0)

        # Radial distance from cutout center (100.0, 35.0)
        radius = d / 2.0
        dist_from_center = math.hypot(c_x - 100.0, c_y - 35.0)
        radial_diff = abs(dist_from_center - radius)
        is_boundary_node = (radial_diff < 0.05) or (c_node == bound_node)

        cutout_results[d] = {
            "node": c_node,
            "x": c_x,
            "y": c_y,
            "seqv": c_seqv,
            "bound_seqv": bound_seqv,
            "bound_node": bound_node,
            "bound_x": bound_x,
            "bound_y": bound_y,
            "is_boundary": is_boundary_node,
            "radial_diff": radial_diff,
            "disp": disp,
            "mass": mass,
            "err_tail": res.err_tail
        }

        print(f"Circle D = {d:.1f} mm Results:")
        print(f"  Governing Node:      {c_node}")
        print(f"  Node Coordinates:    (x = {c_x:.4f} mm, y = {c_y:.4f} mm)")
        print(f"  Constraint Metric:   {c_seqv:.4f} MPa")
        print(f"  Boundary Max Stress: {bound_seqv:.4f} MPa (at node {bound_node}: x={bound_x:.2f}, y={bound_y:.2f})")
        print(f"  Radial Dist:         {dist_from_center:.4f} mm (Hole Radius = {radius:.4f} mm, delta = {radial_diff:.4f} mm)")
        print(f"  Is Cutout-Boundary:  {'YES' if is_boundary_node else 'NO'}")
        print(f"  Max Displacement:    {disp:.6f} mm")
        print(f"  Mass:                {mass:.6f} kg")
        print(f"  .err Tail:\n{res.err_tail if res.err_tail else 'CLEAN (0 errors)'}")

    # -------------------------------------------------------------
    # 3. Plot von Mises Field for D = 45 mm with governing node marked
    # -------------------------------------------------------------
    print("\n--- Generating von Mises Contour Plot for D = 45 mm ---")
    d45_dir = base_dir / "circle_d45"
    coord_file = d45_dir / "d45_coords.txt"
    seqv_file = d45_dir / "d45_seqv.txt"

    coords = {}
    with open(coord_file, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 4:
                try:
                    nid = int(parts[0])
                    coords[nid] = (float(parts[1]), float(parts[2]))
                except ValueError:
                    pass

    stresses = {}
    with open(seqv_file, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 6:
                try:
                    nid = int(parts[0])
                    stresses[nid] = float(parts[5])
                except ValueError:
                    pass

    xs, ys, ss = [], [], []
    for nid, (x, y) in coords.items():
        if nid in stresses:
            xs.append(x)
            ys.append(y)
            ss.append(stresses[nid])

    xs = np.array(xs)
    ys = np.array(ys)
    ss = np.array(ss)

    triang = tri.Triangulation(xs, ys)
    # Mask cutout hole
    xc = triang.x[triang.triangles].mean(axis=1)
    yc = triang.y[triang.triangles].mean(axis=1)
    dist_sq = (xc - 100.0) ** 2 + (yc - 35.0) ** 2
    triang.set_mask(dist_sq < (22.5 ** 2))

    fig, ax = plt.subplots(figsize=(13, 5.5))
    vmin = 0.0
    vmax = 210.0
    levels = np.linspace(vmin, vmax, 22)

    cntr = ax.tricontourf(triang, np.clip(ss, vmin, vmax), levels=levels, cmap='turbo', extend='max')
    cbar = fig.colorbar(cntr, ax=ax, orientation='vertical', fraction=0.03, pad=0.02)
    cbar.set_label('von Mises Stress $\\sigma_{vm}$ (MPa)', fontsize=11, fontweight='semibold')

    # Draw cutout boundary circle
    circle_boundary = plt.Circle((100.0, 35.0), 22.5, color='black', fill=False, linewidth=1.5, linestyle='--')
    ax.add_patch(circle_boundary)

    # Highlight 30 < x < 170 evaluation zone
    ax.axvline(30.0, color='gray', linestyle=':', linewidth=1.2, label='Zone bounds (x=30, 170)')
    ax.axvline(170.0, color='gray', linestyle=':', linewidth=1.2)

    # Mark governing constraint metric node
    d45_data = cutout_results[45.0]
    gov_x = d45_data["x"]
    gov_y = d45_data["y"]
    gov_s = d45_data["seqv"]
    gov_nid = d45_data["node"]
    is_b = d45_data["is_boundary"]

    ax.plot(gov_x, gov_y, marker='*', markersize=16, color='red', markeredgecolor='black',
            markeredgewidth=1.2, label=f'Governing Node {gov_nid} ({gov_s:.2f} MPa)', zorder=10)

    # Annotation callout
    loc_type = "Cutout Boundary Node" if is_b else "Interior Ligament Node"
    ax.annotate(
        f"Governing Node {gov_nid}\n({gov_x:.2f}, {gov_y:.2f}) mm\n$\\sigma_{{vm}} = {gov_s:.2f}$ MPa\n[{loc_type}]",
        xy=(gov_x, gov_y),
        xytext=(gov_x + (15 if gov_x < 100 else -45), gov_y + (12 if gov_y < 35 else -18)),
        arrowprops=dict(facecolor='black', edgecolor='black', arrowstyle='->', lw=1.5),
        bbox=dict(boxstyle='round,pad=0.5', facecolor='white', edgecolor='red', alpha=0.9, lw=1.5),
        fontsize=10, fontweight='bold', zorder=11
    )

    ax.set_title(f'Web von Mises Stress Field: Circle Cutout D = 45 mm at q = 70 N/mm\n'
                 f'Max Constraint Metric Node: {gov_nid} at ({gov_x:.2f}, {gov_y:.2f}) mm | Peak = {gov_s:.2f} MPa',
                 fontsize=12, fontweight='bold')
    ax.set_xlabel('X (mm)', fontsize=11, fontweight='semibold')
    ax.set_ylabel('Y (mm)', fontsize=11, fontweight='semibold')
    ax.set_xlim(-5, 205)
    ax.set_ylim(-5, 75)
    ax.set_aspect('equal')
    ax.grid(True, linestyle=':', alpha=0.4)
    ax.legend(loc='upper right', framealpha=0.9)

    plt.tight_layout()
    fig_win = base_dir / "part1_d45_stress_field.png"
    fig_proj = (OUT_ROOT / "part1_d45_stress_field.png")
    plt.savefig(fig_win, dpi=200)
    plt.savefig(fig_proj, dpi=200)
    plt.close()
    print(f"Plot saved to:\n  {fig_win}\n  {fig_proj}")

    # -------------------------------------------------------------
    # 4. Summary Table of Diagnosis
    # -------------------------------------------------------------
    print("\n" + "=" * 78)
    print("PART 1 SUMMARY DIAGNOSIS TABLE (q = 70 N/mm)")
    print("=" * 78)
    print(f"{'Case':<16} {'Gov Node':<10} {'X (mm)':<10} {'Y (mm)':<10} {'Sigma (MPa)':<14} {'Boundary Stress':<18} {'Is Boundary?':<14}")
    print("-" * 92)
    print(f"{'Solid Baseline':<16} {b_node:<10} {b_x:<10.4f} {b_y:<10.4f} {b_seqv:<14.4f} {'N/A':<18} {'NO (solid)':<14}")
    for d in circle_diameters:
        info = cutout_results[d]
        b_str = f"{info['bound_seqv']:.4f}"
        is_b_str = "YES" if info['is_boundary'] else "NO"
        print(f"{f'Circle D={int(d)}':<16} {info['node']:<10} {info['x']:<10.4f} {info['y']:<10.4f} {info['seqv']:<14.4f} {b_str:<18} {is_b_str:<14}")
    print("=" * 78)

    # -------------------------------------------------------------
    # 5. Git Commit Part 1
    # -------------------------------------------------------------
    # Copy src and new artifacts to C:\ribtest for tracking
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

if __name__ == "__main__":
    run_part1()
