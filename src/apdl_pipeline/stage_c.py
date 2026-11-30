from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import sys
from pathlib import Path
from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch

def run_stage_c():
    base_dir = (RUN_ROOT / "stage_c")
    base_dir.mkdir(parents=True, exist_ok=True)

    cases = [
        {"id": 1, "cut_size": 3.0, "glb_size": 3.0, "desc": "Coarse"},
        {"id": 2, "cut_size": 1.5, "glb_size": 2.0, "desc": "Medium"},
        {"id": 3, "cut_size": 0.75, "glb_size": 2.0, "desc": "Fine"},
        {"id": 4, "cut_size": 0.40, "glb_size": 1.5, "desc": "Very Fine"},
    ]

    print("=" * 70)
    print("STAGE C: MESH CONVERGENCE STUDY (Circle D=30 mm, X=100 mm)")
    print("=" * 70)

    rows = []
    prev_stress = None

    for c in cases:
        case_dir = base_dir / f"case_{c['id']}"
        cfg = WebModelConfig(
            cut_shp=1,
            cut_x=100.0,
            cut_d=30.0,
            esize_glb=c["glb_size"],
            esize_cut=c["cut_size"],
            load_val=40.0
        )
        apdl = generate_web_apdl(cfg, title=f"STAGE C MESH CONV - {c['desc']}")
        jobname = f"mesh_case_{c['id']}"

        print(f"Solving Case {c['id']} ({c['desc']}): cutout_size={c['cut_size']} mm, global_size={c['glb_size']} mm...")
        res = run_ansys_batch(apdl, case_dir, jobname=jobname)

        if not res.success:
            print(f"FAILED: {res.error_message}")
            sys.exit(1)

        elem_cnt = 0
        node_cnt = 0
        out_file = case_dir / f"{jobname}.out"
        with open(out_file) as f:
            for line in f:
                if "Element count:" in line and "%NUM_ELEM%" not in line:
                    parts = line.strip().split()
                    try:
                        elem_cnt = int(float(parts[-1]))
                    except ValueError:
                        pass
                elif "Node count:" in line and "%NUM_NODE%" not in line:
                    parts = line.strip().split()
                    try:
                        node_cnt = int(float(parts[-1]))
                    except ValueError:
                        pass

        stress = res.results.get("stress", 0.0)
        disp = res.results.get("displacement", 0.0)
        mass = res.results.get("mass", 0.0)

        change_pct = 0.0
        if prev_stress is not None:
            change_pct = abs(stress - prev_stress) / prev_stress * 100.0

        rows.append({
            "id": c["id"],
            "desc": c["desc"],
            "cut_size": c["cut_size"],
            "glb_size": c["glb_size"],
            "elems": elem_cnt,
            "nodes": node_cnt,
            "stress": stress,
            "change_pct": change_pct,
            "disp": disp,
            "mass": mass,
            "err": res.err_tail,
            "out_tail": res.out_tail
        })
        prev_stress = stress

    # Print Table
    print("\n" + "=" * 90)
    print(f"{'Case':<6} {'Cut Size':<10} {'Glb Size':<10} {'Elements':<10} {'Nodes':<10} {'Stress (MPa)':<14} {'Change (%)':<12} {'Disp (mm)':<10}")
    print("-" * 90)
    for r in rows:
        chg_str = f"{r['change_pct']:.3f}%" if r["id"] > 1 else "Baseline"
        print(f"{r['id']:<6} {r['cut_size']:<10.2f} {r['glb_size']:<10.2f} {r['elems']:<10} {r['nodes']:<10} {r['stress']:<14.4f} {chg_str:<12} {r['disp']:<10.4f}")
    print("=" * 90)

    converged = rows[-1]["change_pct"] < 3.0
    print(f"\nFinal step change: {rows[-1]['change_pct']:.3f}% (< 3.0% requirement: {'PASSED' if converged else 'FAILED'})")
    return rows

if __name__ == "__main__":
    run_stage_c()
