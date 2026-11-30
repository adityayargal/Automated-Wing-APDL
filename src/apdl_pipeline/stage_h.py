from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
from pathlib import Path
from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch

def run_stage_h():
    workdir = (RUN_ROOT / "stage_h")
    workdir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("STAGE H: LOAD CALIBRATION (D=45 mm Circle at X=100 mm)")
    print("=" * 70)

    # 1. Baseline evaluation at q0 = 40 N/mm
    q0 = 40.0
    cfg0 = WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=45.0, esize_glb=2.0, esize_cut=1.5, load_val=q0)
    apdl0 = generate_web_apdl(cfg0, title="STAGE H: D=45 INITIAL RUN")
    res0 = run_ansys_batch(apdl0, workdir / "initial_q40", jobname="initial_q40")
    if not res0.success:
        raise RuntimeError(f"Initial run failed: {res0.error_message}")

    c0 = res0.results["constraint_metric"]
    b0 = res0.results["boundary_stress"]
    u0 = res0.results["displacement"]
    m0 = res0.results["mass"]

    target_pct = 0.90
    yield_limit = 230.0  # Sy / 1.5 = 345 / 1.5
    target_stress = target_pct * yield_limit  # 207 MPa

    # Linear scaling calculation
    scale_factor = target_stress / c0
    q_calibrated = round(q0 * scale_factor, 1)  # 70.0 N/mm

    print(f"Initial load (q0):           {q0:.1f} N/mm")
    print(f"Initial constraint stress:   {c0:.4f} MPa")
    print(f"Target stress (90% of 230):  {target_stress:.2f} MPa")
    print(f"Scale factor:                {scale_factor:.4f}")
    print(f"Calibrated load:             {q_calibrated:.1f} N/mm")

    # 2. Re-solve at calibrated load
    cfg_cal = WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=45.0, esize_glb=2.0, esize_cut=1.5, load_val=q_calibrated)
    apdl_cal = generate_web_apdl(cfg_cal, title=f"STAGE H: D=45 CALIBRATED RUN Q={q_calibrated}")
    res_cal = run_ansys_batch(apdl_cal, workdir / "calibrated_q70", jobname="calibrated_q70")
    if not res_cal.success:
        raise RuntimeError(f"Calibrated solve failed: {res_cal.error_message}")

    c_cal = res_cal.results["constraint_metric"]
    b_cal = res_cal.results["boundary_stress"]
    u_cal = res_cal.results["displacement"]
    actual_pct = (c_cal / yield_limit) * 100.0

    print("\n" + "=" * 65)
    print("STAGE H CALIBRATION RESULTS")
    print("-" * 65)
    print(f"Frozen Calibrated Load (LOAD):  {q_calibrated:.1f} N/mm")
    print(f"Cutout Boundary Stress:         {b_cal:.4f} MPa")
    print(f"Constraint Metric Stress:       {c_cal:.4f} MPa")
    print(f"Percentage of 230 MPa Limit:    {actual_pct:.2f}% (Target: 85-95%)")
    print(f"Max Displacement at {q_calibrated:.1f} N/mm:   {u_cal:.4f} mm")
    print(f"Web Mass:                       {m0:.6f} kg")
    print("=" * 65)

    passed = 85.0 <= actual_pct <= 95.0
    print(f"Stage H Calibration Status: {'PASSED' if passed else 'FAILED'}")

    return {
        "calibrated_load": q_calibrated,
        "boundary_stress": b_cal,
        "constraint_metric": c_cal,
        "actual_pct": actual_pct,
        "displacement": u_cal,
        "passed": passed,
        "err_tail": res_cal.err_tail,
        "out_tail": res_cal.out_tail
    }

if __name__ == "__main__":
    run_stage_h()
