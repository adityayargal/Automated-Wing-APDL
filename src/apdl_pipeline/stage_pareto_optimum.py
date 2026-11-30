from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def is_pareto_efficient(costs, maximize=False):
    """
    Find the Pareto-efficient points.
    costs: (n_points, n_objectives) array where ALL objectives are to be MINIMIZED.
    """
    is_efficient = np.ones(costs.shape[0], dtype=bool)
    for i, c in enumerate(costs):
        if is_efficient[i]:
            # Keep any point with a lower cost in at least one objective
            # and strictly worse in none
            is_efficient[is_efficient] = np.any(costs[is_efficient] < c, axis=1) | np.all(costs[is_efficient] == c, axis=1)
            is_efficient[i] = True  # Keep self
    return is_efficient

def run_pareto_analysis():
    csv_path = (OUT_ROOT / "feasibility_analysis.csv")
    with open(csv_path, "r", newline="") as f:
        reader = csv.DictReader(f)
        all_rows = list(reader)
        
    for r in all_rows:
        r["mass"] = float(r["mass"])
        r["constraint_metric"] = float(r["constraint_metric"])
        r["displacement"] = float(r["displacement"])
        r["efficiency"] = float(r["efficiency"])
        r["ligament"] = float(r["ligament"])
        r["stress_margin_MPa"] = float(r["stress_margin_MPa"])
        r["feasible"] = (r["feasible"].lower() == "true")
        
        # parse inputs
        parts = dict(p.split("=") for p in r["inputs"].split(","))
        for k, v in parts.items():
            r[k] = float(v)

    # 1. Separate by shape
    circles = [r for r in all_rows if r["shape"] == "circle"]
    ellipses = [r for r in all_rows if r["shape"] == "ellipse"]
    
    print("=" * 80)
    print("PARETO OPTIMIZATION & DESIGN ANALYSIS FROM DATASET")
    print("=" * 80)
    print(f"Total Circles: {len(circles)} (Feasible: {sum(1 for r in circles if r['feasible'])})")
    print(f"Total Ellipses: {len(ellipses)} (Feasible: {sum(1 for r in ellipses if r['feasible'])})")
    
    # 2. Pareto Fronts for Feasible Designs
    # Objective 1: Mass vs Stress (min Mass, min Stress)
    # Objective 2: Mass vs Efficiency (min Mass, max Efficiency -> min -Eff)
    # Objective 3: Mass vs Displacement (min Mass, min Disp)
    
    def get_pareto(data_list, obj_type):
        if not data_list:
            return []
        masses = np.array([r["mass"] for r in data_list])
        if obj_type == "stress":
            costs = np.column_stack([masses, [r["constraint_metric"] for r in data_list]])
        elif obj_type == "efficiency":
            costs = np.column_stack([masses, [-r["efficiency"] for r in data_list]])
        elif obj_type == "displacement":
            costs = np.column_stack([masses, [r["displacement"] for r in data_list]])
        mask = is_pareto_efficient(costs)
        pareto_pts = [data_list[i] for i in range(len(data_list)) if mask[i]]
        return sorted(pareto_pts, key=lambda x: x["mass"])

    c_feas = [r for r in circles if r["feasible"]]
    e_feas = [r for r in ellipses if r["feasible"]]

    c_p_stress = get_pareto(c_feas, "stress")
    c_p_eff = get_pareto(c_feas, "efficiency")
    c_p_disp = get_pareto(c_feas, "displacement")

    e_p_stress = get_pareto(e_feas, "stress")
    e_p_eff = get_pareto(e_feas, "efficiency")
    e_p_disp = get_pareto(e_feas, "displacement")

    print("\n--- CIRCLE PARETO FRONT: Mass vs Constraint Stress ---")
    print(f"{'Input':<20} {'Mass (g)':<12} {'Stress (MPa)':<14} {'Margin (MPa)':<14} {'Disp (mm)':<12} {'Eff (kN/mm/kg)':<14}")
    for r in c_p_stress:
        print(f"{r['inputs']:<20} {r['mass']*1000:<12.2f} {r['constraint_metric']:<14.2f} {r['stress_margin_MPa']:<14.2f} {r['displacement']:<12.4f} {r['efficiency']/1000:<14.1f}")

    print("\n--- ELLIPSE PARETO FRONT: Mass vs Constraint Stress ---")
    print(f"{'Input':<28} {'Mass (g)':<12} {'Stress (MPa)':<14} {'Margin (MPa)':<14} {'Disp (mm)':<12} {'Eff (kN/mm/kg)':<14}")
    for r in e_p_stress:
        print(f"{r['inputs']:<28} {r['mass']*1000:<12.2f} {r['constraint_metric']:<14.2f} {r['stress_margin_MPa']:<14.2f} {r['displacement']:<12.4f} {r['efficiency']/1000:<14.1f}")

    # 3. Best overall designs
    # Baseline solid flanged mass = 0.065052 kg (65.05 g)
    base_mass = 0.065052
    
    # Best circle: lowest mass among feasible circles
    best_circle = min(c_feas, key=lambda x: x["mass"])
    # Best ellipse: lowest mass among feasible ellipses
    best_ellipse = min(e_feas, key=lambda x: x["mass"])
    # Overall best
    overall_best = best_ellipse if best_ellipse["mass"] < best_circle["mass"] else best_circle

    print("\n" + "=" * 80)
    print("BEST DESIGNS BY SHAPE (Minimum Mass Subject to Feasibility)")
    print("=" * 80)
    print(f"Solid Baseline Mass: {base_mass*1000:.2f} g")
    print(f"Best Circle:  {best_circle['inputs']}")
    print(f"  Mass:       {best_circle['mass']*1000:.2f} g (Saved: {(base_mass - best_circle['mass'])/base_mass*100:.2f}%)")
    print(f"  Stress:     {best_circle['constraint_metric']:.2f} MPa (Margin: {best_circle['stress_margin_MPa']:.2f} MPa)")
    print(f"  Disp:       {best_circle['displacement']:.4f} mm (Margin: {0.3629 - best_circle['displacement']:.4f} mm)")
    print(f"  Efficiency: {best_circle['efficiency']/1000:.1f} kN/mm/kg")
    
    print(f"\nBest Ellipse: {best_ellipse['inputs']}")
    print(f"  Mass:       {best_ellipse['mass']*1000:.2f} g (Saved: {(base_mass - best_ellipse['mass'])/base_mass*100:.2f}%)")
    print(f"  Stress:     {best_ellipse['constraint_metric']:.2f} MPa (Margin: {best_ellipse['stress_margin_MPa']:.2f} MPa)")
    print(f"  Disp:       {best_ellipse['displacement']:.4f} mm (Margin: {0.3629 - best_ellipse['displacement']:.4f} mm)")
    print(f"  Efficiency: {best_ellipse['efficiency']/1000:.1f} kN/mm/kg")

    # 4. Sensitivity table of the best design vs q = 80, 94.51, 110 N/mm
    print("\n" + "=" * 80)
    print(f"SENSITIVITY TABLE FOR BEST DESIGN ({overall_best['shape'].upper()}: {overall_best['inputs']})")
    print("=" * 80)
    q_vals = [80.0, 94.51, 110.0]
    sens_rows = []
    print(f"{'Load q (N/mm)':<15} {'Factor':<10} {'Stress (MPa)':<14} {'Stress Margin':<16} {'Disp (mm)':<12} {'Disp Margin':<14} {'Feasible':<10}")
    print("-" * 85)
    for q in q_vals:
        factor = q / 94.51
        s_scaled = overall_best["constraint_metric"] * factor
        d_scaled = overall_best["displacement"] * factor
        s_marg = 230.0 - s_scaled
        d_marg = 0.3629 - d_scaled
        feas = (s_scaled <= 230.0) and (d_scaled <= 0.3629)
        sens_rows.append({
            "q": q, "factor": factor, "stress": s_scaled, "stress_margin": s_marg,
            "disp": d_scaled, "disp_margin": d_marg, "feasible": feas
        })
        print(f"{q:<15.2f} {factor:<10.4f} {s_scaled:<14.2f} {s_marg:<16.2f} {d_scaled:<12.4f} {d_marg:<14.4f} {str(feas):<10}")
    print("=" * 85)

    # 5. Plot Pareto Fronts
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 5.5))
    fig.suptitle('Multi-Objective Pareto Analysis: Circles vs Ellipses (q = 94.51 N/mm)', fontsize=13, fontweight='bold')

    # Panel 1: Mass vs Constraint Stress
    ax1.scatter([r["mass"]*1000 for r in circles if not r["feasible"]], [r["constraint_metric"] for r in circles if not r["feasible"]], color='lightblue', alpha=0.4, label='Circle (Infeasible)')
    ax1.scatter([r["mass"]*1000 for r in circles if r["feasible"]], [r["constraint_metric"] for r in circles if r["feasible"]], color='blue', alpha=0.7, label='Circle (Feasible)')
    ax1.plot([r["mass"]*1000 for r in c_p_stress], [r["constraint_metric"] for r in c_p_stress], 'b-', linewidth=2, label='Circle Pareto')

    ax1.scatter([r["mass"]*1000 for r in ellipses if not r["feasible"]], [r["constraint_metric"] for r in ellipses if not r["feasible"]], color='moccasin', alpha=0.4, label='Ellipse (Infeasible)')
    ax1.scatter([r["mass"]*1000 for r in ellipses if r["feasible"]], [r["constraint_metric"] for r in ellipses if r["feasible"]], color='orange', alpha=0.7, label='Ellipse (Feasible)')
    ax1.plot([r["mass"]*1000 for r in e_p_stress], [r["constraint_metric"] for r in e_p_stress], 'r-', linewidth=2, label='Ellipse Pareto')

    ax1.axhline(230.0, color='red', linestyle='--', label='Stress Limit (230 MPa)')
    ax1.set_xlabel('Mass (g)', fontweight='semibold')
    ax1.set_ylabel('Constraint Metric (MPa)', fontweight='semibold')
    ax1.set_title('1. Mass vs Constraint Stress')
    ax1.legend(fontsize=8, loc='upper left')
    ax1.grid(True, linestyle=':', alpha=0.6)

    # Panel 2: Mass vs Efficiency
    ax2.scatter([r["mass"]*1000 for r in c_feas], [r["efficiency"]/1000 for r in c_feas], color='blue', alpha=0.6)
    ax2.plot([r["mass"]*1000 for r in c_p_eff], [r["efficiency"]/1000 for r in c_p_eff], 'b-', linewidth=2, label='Circle Pareto')
    ax2.scatter([r["mass"]*1000 for r in e_feas], [r["efficiency"]/1000 for r in e_feas], color='orange', alpha=0.6)
    ax2.plot([r["mass"]*1000 for r in e_p_eff], [r["efficiency"]/1000 for r in e_p_eff], 'r-', linewidth=2, label='Ellipse Pareto')
    ax2.set_xlabel('Mass (g)', fontweight='semibold')
    ax2.set_ylabel('Efficiency (kN/mm / kg)', fontweight='semibold')
    ax2.set_title('2. Mass vs Structural Efficiency')
    ax2.legend(fontsize=8, loc='lower left')
    ax2.grid(True, linestyle=':', alpha=0.6)

    # Panel 3: Mass vs Displacement
    ax3.scatter([r["mass"]*1000 for r in c_feas], [r["displacement"] for r in c_feas], color='blue', alpha=0.6)
    ax3.plot([r["mass"]*1000 for r in c_p_disp], [r["displacement"] for r in c_p_disp], 'b-', linewidth=2, label='Circle Pareto')
    ax3.scatter([r["mass"]*1000 for r in e_feas], [r["displacement"] for r in e_feas], color='orange', alpha=0.6)
    ax3.plot([r["mass"]*1000 for r in e_p_disp], [r["displacement"] for r in e_p_disp], 'r-', linewidth=2, label='Ellipse Pareto')
    ax3.axhline(0.3629, color='red', linestyle='--', label='Disp Limit (0.3629 mm)')
    ax3.set_xlabel('Mass (g)', fontweight='semibold')
    ax3.set_ylabel('Max Displacement (mm)', fontweight='semibold')
    ax3.set_title('3. Mass vs Displacement')
    ax3.legend(fontsize=8, loc='upper left')
    ax3.grid(True, linestyle=':', alpha=0.6)

    plt.tight_layout()
    plot_path = (OUT_ROOT / "pareto_fronts.png")
    plt.savefig(plot_path, dpi=200)
    plt.close()
    
    import subprocess
    pass  # (ported) auto git commit removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

    return {
        "best_circle": best_circle,
        "best_ellipse": best_ellipse,
        "overall_best": overall_best,
        "sens_rows": sens_rows
    }

if __name__ == "__main__":
    run_pareto_analysis()
