from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
from pathlib import Path
from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch

def run_ellipse_convergence():
    workdir = (RUN_ROOT / "stage_ellipse_conv")
    workdir.mkdir(parents=True, exist_ok=True)

    w_val = 60.0
    h_val = 20.0
    x_val = 100.0
    rho_min = ((h_val / 2.0) ** 2) / (w_val / 2.0)  # 3.3333 mm

    print("=" * 80)
    print("STAGE ELLIPSE CONVERGENCE: MOST ELONGATED CASE (W=60 mm, H=20 mm)")
    print(f"End Curvature Radius (rho_min = b^2/a): {rho_min:.4f} mm")
    print("=" * 80)

    cases = [
        {"id": 1, "cut_size": 1.50, "glb_size": 2.5, "desc": "Coarse (~rho/2.2)"},
        {"id": 2, "cut_size": 1.00, "glb_size": 2.0, "desc": "Medium (~rho/3.3)"},
        {"id": 3, "cut_size": 0.50, "glb_size": 1.5, "desc": "Fine (~rho/6.7)"},
        {"id": 4, "cut_size": 0.35, "glb_size": 1.2, "desc": "V.Fine (~rho/9.5)"},
    ]

    rows = []
    prev_stress = None

    for c in cases:
        case_dir = workdir / f"case_{c['id']}"
        cfg = WebModelConfig(
            cut_shp=2,
            cut_x=x_val,
            cut_w=w_val,
            cut_h=h_val,
            esize_glb=c["glb_size"],
            esize_cut=c["cut_size"],
            load_val=70.0
        )
        apdl = generate_web_apdl(cfg, title=f"ELLIPSE CONV CASE {c['id']}")
        jobname = f"ellipse_{c['id']}"

        print(f"Solving Case {c['id']} ({c['desc']}): cutout_size={c['cut_size']:.2f} mm...")
        res = run_ansys_batch(apdl, case_dir, jobname=jobname)
        if not res.success:
            raise RuntimeError(f"Case {c['id']} failed: {res.error_message}")

        elem_cnt = 0
        node_cnt = 0
        with open(case_dir / f"{jobname}.out") as f:
            for line in f:
                if "Element count:" in line and "%NUM_ELEM%" not in line:
                    elem_cnt = int(float(line.strip().split()[-1]))
                elif "Node count:" in line and "%NUM_NODE%" not in line:
                    node_cnt = int(float(line.strip().split()[-1]))

        b_stress = res.results.get("boundary_stress", 0.0)
        c_metric = res.results.get("constraint_metric", 0.0)
        disp = res.results.get("displacement", 0.0)
        mass = res.results.get("mass", 0.0)

        change_pct = 0.0
        if prev_stress is not None:
            change_pct = abs(b_stress - prev_stress) / prev_stress * 100.0

        rows.append({
            "id": c["id"],
            "desc": c["desc"],
            "cut_size": c["cut_size"],
            "glb_size": c["glb_size"],
            "elems": elem_cnt,
            "nodes": node_cnt,
            "boundary_stress": b_stress,
            "constraint_metric": c_metric,
            "change_pct": change_pct,
            "disp": disp,
            "mass": mass
        })
        prev_stress = b_stress

    print("\n" + "=" * 105)
    print(f"{'Case':<6} {'Cut Size':<10} {'Glb Size':<10} {'Elements':<10} {'Nodes':<10} {'Bound Stress(MPa)':<19} {'Change (%)':<12} {'Constraint(MPa)':<16}")
    print("-" * 105)
    for r in rows:
        chg_str = f"{r['change_pct']:.3f}%" if r["id"] > 1 else "Baseline"
        print(f"{r['id']:<6} {r['cut_size']:<10.2f} {r['glb_size']:<10.2f} {r['elems']:<10} {r['nodes']:<10} {r['boundary_stress']:<19.4f} {chg_str:<12} {r['constraint_metric']:<16.4f}")
    print("=" * 105)

    converged = rows[-1]["change_pct"] < 3.0
    print(f"\nFinal step change: {rows[-1]['change_pct']:.3f}% (< 3.0% threshold: {'CONVERGED' if converged else 'NOT CONVERGED'})")
    return rows

if __name__ == "__main__":
    run_ellipse_convergence()
