from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import subprocess
from pathlib import Path
from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch
pass  # (ported) auto git commit removed

def run_ellipse_convergence():
    workdir = (RUN_ROOT / "stage_ellipse_conv_flanges")
    workdir.mkdir(parents=True, exist_ok=True)

    print("=" * 84)
    print("STEP 1: ELLIPSE MESH CONVERGENCE (W=60, H=20, X=100) WITH FLANGES ON (q = 94.51 N/mm)")
    print("=" * 84)

    # Minimum curvature radius: rho_min = b^2 / a = 10^2 / 30 = 3.333 mm
    # Standard formula: ESIZE_CUT = min(1.0, rho_min / 3.0) = 1.0 mm
    refinements = [
        {"lvl": 1, "esize_cut": 1.50, "desc": "Coarse"},
        {"lvl": 2, "esize_cut": 1.00, "desc": "Baseline (formula: rho_min/3.0)"},
        {"lvl": 3, "esize_cut": 0.50, "desc": "Fine"},
        {"lvl": 4, "esize_cut": 0.35, "desc": "Very Fine"}
    ]

    results = []
    prev_stress = None

    for r in refinements:
        lvl = r["lvl"]
        cut_size = r["esize_cut"]
        case_dir = workdir / f"lvl_{lvl}"

        cfg = WebModelConfig(
            cut_shp=2,
            cut_x=100.0,
            cut_w=60.0,
            cut_h=20.0,
            esize_glb=2.0,
            esize_cut=cut_size,
            load_val=94.51,
            flanges=True
        )
        apdl = generate_web_apdl(cfg, title=f"ELLIPSE CONV LVL {lvl}: CUT={cut_size:.2f}")
        jobname = f"el_conv_lvl{lvl}"

        print(f"Solving Level {lvl}: ESIZE_CUT = {cut_size:.2f} mm ({r['desc']})...")
        res = run_ansys_batch(apdl, case_dir, jobname=jobname)

        if not res.success:
            raise RuntimeError(f"Convergence run lvl {lvl} failed: {res.error_message}\n{res.err_tail}")

        b_stress = res.results.get("boundary_stress", 0.0)
        c_metric = res.results.get("constraint_metric", 0.0)
        disp = res.results.get("displacement", 0.0)
        mass = res.results.get("mass", 0.0)

        # Parse element count from .out file
        out_file = case_dir / f"{jobname}.out"
        num_elems = 0
        if out_file.exists():
            with open(out_file, "r") as f:
                for line in f:
                    if "Element count:" in line:
                        try:
                            num_elems = int(float(line.split()[-1]))
                        except ValueError:
                            pass

        step_change = None
        if prev_stress is not None:
            step_change = abs(b_stress - prev_stress) / prev_stress * 100.0

        results.append({
            "level": lvl,
            "cut_size": cut_size,
            "desc": r["desc"],
            "elements": num_elems,
            "boundary_stress": b_stress,
            "constraint_metric": c_metric,
            "displacement": disp,
            "mass": mass,
            "step_change": step_change,
            "err_tail": res.err_tail
        })
        prev_stress = b_stress

    print("\n" + "=" * 96)
    print("ELLIPSE MESH CONVERGENCE TABLE (W=60, H=20, X=100, Flanges ON, q = 94.51 N/mm)")
    print("=" * 96)
    print(f"{'Level':<7} {'Cutout Size (mm)':<18} {'Elements':<10} {'Boundary (MPa)':<16} {'Step Change %':<15} {'Constraint (MPa)':<18} {'Disp (mm)':<10}")
    print("-" * 96)
    for res in results:
        sc_str = f"{res['step_change']:.3f}%" if res['step_change'] is not None else "-"
        print(f"{res['level']:<7} {res['cut_size']:<18.2f} {res['elements']:<10} {res['boundary_stress']:<16.4f} {sc_str:<15} {res['constraint_metric']:<18.4f} {res['displacement']:<10.4f}")
    print("=" * 96)

    final_step = results[-1]["step_change"]
    print(f"\nFinal step change (0.50 mm -> 0.35 mm): {final_step:.3f}%")
    if final_step < 3.0:
        print(">> PASSED: Step change < 3.0%. Convergence achieved with analytical ellipse modeling on flanged web!")
    else:
        print(">> FAILED: Step change exceeds 3.0% limit.")

    # Mirror and Git commit Step 1
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed

    return results

if __name__ == "__main__":
    run_ellipse_convergence()
