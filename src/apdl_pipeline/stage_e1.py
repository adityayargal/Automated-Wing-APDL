from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
from pathlib import Path
from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch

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

def run_stage_e1():
    workdir = (RUN_ROOT / "stage_e1")
    workdir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("STAGE E1: FIRST CUTOUT RESULT (Circle D=30 mm, X=100 mm vs Baseline)")
    print("=" * 70)

    # 1. Baseline
    cfg_base = WebModelConfig(cut_shp=0, esize_glb=2.0, esize_cut=1.0, load_val=40.0)
    apdl_base = generate_web_apdl(cfg_base, title="STAGE E1: BASELINE SOLID WEB")
    res_base = run_ansys_batch(apdl_base, workdir / "baseline", jobname="baseline")
    if not res_base.success:
        raise RuntimeError(f"Baseline run failed: {res_base.error_message}")

    # 2. Cutout D=30
    cfg_d30 = WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=30.0, esize_glb=2.0, esize_cut=1.0, load_val=40.0)
    apdl_d30 = generate_web_apdl(cfg_d30, title="STAGE E1: CUTOUT D=30 WEB")
    res_d30 = run_ansys_batch(apdl_d30, workdir / "cutout_d30", jobname="cutout_d30")
    if not res_d30.success:
        raise RuntimeError(f"Cutout D=30 run failed: {res_d30.error_message}")

    m_base = res_base.results["mass"]
    c_base = res_base.results["constraint_metric"]
    u_base = res_base.results["displacement"]

    m_d30 = res_d30.results["mass"]
    b_d30 = res_d30.results["boundary_stress"]
    c_d30 = res_d30.results["constraint_metric"]
    u_d30 = res_d30.results["displacement"]

    # Footprint stress in baseline
    base_nodal_txt = (RUN_ROOT / "stage_e3/baseline_nodal_stress.txt")
    if not base_nodal_txt.exists():
        base_nodal_txt = (OUT_ROOT / "baseline_nodal_stress.txt")
    fp_stress = get_baseline_footprint_stress(base_nodal_txt, xc=100.0, yc=35.0, radius=15.0)

    # Local Kt
    kt_local = b_d30 / fp_stress if fp_stress > 0 else 0.0
    mass_saved_pct = (m_base - m_d30) / m_base * 100.0

    print("\n" + "=" * 70)
    print(f"{'Metric':<32} {'Baseline (Solid)':<18} {'Cutout (D=30)':<18}")
    print("-" * 70)
    print(f"{'Mass (kg)':<32} {m_base:<18.6f} {m_d30:<18.6f}")
    print(f"{'Cutout Boundary Stress (MPa)':<32} {'-':<18} {b_d30:<18.4f}")
    print(f"{'Baseline Footprint Stress (MPa)':<32} {fp_stress:<18.4f} {'-':<18}")
    print(f"{'Local Kt (Boundary / Footprint)':<32} {'-':<18} {kt_local:<18.4f}")
    print(f"{'Constraint Metric Stress (MPa)':<32} {c_base:<18.4f} {c_d30:<18.4f}")
    print(f"{'Max Displacement (mm)':<32} {u_base:<18.4f} {u_d30:<18.4f}")
    print(f"{'Mass Saved (%)':<32} {'-':<18} {mass_saved_pct:<18.2f}%")
    print("=" * 70)

    return {
        "mass_base": m_base,
        "mass_d30": m_d30,
        "boundary_stress": b_d30,
        "footprint_stress": fp_stress,
        "kt_local": kt_local,
        "constraint_metric_base": c_base,
        "constraint_metric_d30": c_d30,
        "disp_base": u_base,
        "disp_d30": u_d30,
        "mass_saved_pct": mass_saved_pct,
        "err_tail": res_d30.err_tail,
        "out_tail": res_d30.out_tail
    }

if __name__ == "__main__":
    run_stage_e1()
