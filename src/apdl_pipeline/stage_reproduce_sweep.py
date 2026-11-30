from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
from pathlib import Path
from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch
pass  # (ported) auto git commit removed
import subprocess

def run_reproduction_cases():
    workdir = (RUN_ROOT / "reproduction_cases")
    workdir.mkdir(parents=True, exist_ok=True)
    
    test_cases = [
        {"name": "repro_D30_X75", "D": 30.0, "X": 75.0, "ref_constraint": 275.21153},
        {"name": "repro_D45_X95", "D": 45.0, "X": 95.0, "ref_constraint": 228.370542},
        {"name": "repro_D20_X85", "D": 20.0, "X": 85.0, "ref_constraint": 177.091324},
    ]
    
    results = []
    print("=" * 85)
    print("RUNNING REPRODUCTION CASES THROUGH ANSYS DRIVER (q = 94.51 N/mm, Flanges ON)")
    print("=" * 85)
    
    for tc in test_cases:
        c_dir = workdir / tc["name"]
        cfg = WebModelConfig(
            cut_shp=1,
            cut_x=tc["X"],
            cut_d=tc["D"],
            flanges=True,
            h_flange=4.0,
            thick_flange=3.0,
            load_val=94.51,
            esize_glb=2.0,
            esize_cut=max(0.5, tc["D"] / 30.0)
        )
        apdl = generate_web_apdl(cfg, title=f"REPRO: D={tc['D']} X={tc['X']}")
        print(f"Solving {tc['name']} (D={tc['D']} mm, X={tc['X']} mm)...")
        res_txt = c_dir / "results.txt"
        if not res_txt.exists():
            res = run_ansys_batch(apdl, c_dir, jobname=tc["name"])
            if not res.success:
                raise RuntimeError(f"Case {tc['name']} failed: {res.error_message}")
        
        # Parse results.txt
        res_dict = {}
        with open(c_dir / "results.txt", "r") as rf:
            for line in rf:
                parts = line.strip().split()
                if len(parts) >= 2:
                    try:
                        res_dict[parts[0]] = float(parts[1])
                    except ValueError:
                        pass
        
        err_tail = ""
        err_file = c_dir / f"{tc['name']}.err"
        if err_file.exists():
            with open(err_file, "r", errors="ignore") as ef:
                err_tail = ef.read().strip()
                
        c_metric = res_dict.get("constraint_metric", 0.0)
        b_stress = res_dict.get("boundary_stress", 0.0)
        disp = res_dict.get("displacement", 0.0)
        mass = res_dict.get("mass", 0.0)
        ref = tc["ref_constraint"]
        diff = abs(c_metric - ref)
        diff_pct = diff / ref * 100.0
        
        results.append({
            "name": tc["name"],
            "D": tc["D"],
            "X": tc["X"],
            "boundary_stress": b_stress,
            "constraint_metric": c_metric,
            "ref_constraint": ref,
            "diff_pct": diff_pct,
            "displacement": disp,
            "mass": mass,
            "err_tail": err_tail
        })
        
    print("\n" + "=" * 95)
    print(f"{'Case':<16} {'D(mm)':<7} {'X(mm)':<7} {'FEA Metric (MPa)':<18} {'Ref Target (MPa)':<18} {'Diff %':<10} {'Disp(mm)':<10}")
    print("-" * 95)
    for r in results:
        print(f"{r['name']:<16} {r['D']:<7.1f} {r['X']:<7.1f} {r['constraint_metric']:<18.4f} {r['ref_constraint']:<18.4f} {r['diff_pct']:<10.4f}% {r['displacement']:<10.4f}")
    print("=" * 95)
    
    print("\nANSYS Error Log Tails (.err):")
    for r in results:
        print(f"--- {r['name']} (.err) ---")
        print(r['err_tail'].strip() if r['err_tail'].strip() else "(0 Errors, 0 Warnings)")
        
    # Git commit
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed
    return results

if __name__ == "__main__":
    run_reproduction_cases()
