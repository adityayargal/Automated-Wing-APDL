from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
from pathlib import Path
from apdl_pipeline.config import WebModelConfig
from apdl_pipeline.runner import run_ansys_batch, RunResult

def test_stiffness_regression() -> dict:
    """
    Regression test:
    With flanges OFF, q=70 N/mm, circle D=30, X=100:
    Must give stiffness ~ 54,366 N/mm and efficiency ~ 980,768 N/mm/kg.
    """
    workdir = (RUN_ROOT / "stage_g/test_case_1_d30_x100")
    # Read existing results or re-run
    res_txt = workdir / "results.txt"
    if res_txt.exists():
        parsed = {}
        with open(res_txt, "r") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 2:
                    try:
                        parsed[parts[0]] = float(parts[1])
                    except ValueError:
                        pass
        disp = parsed["displacement"]
        mass = parsed["mass"]
    else:
        cfg = WebModelConfig(cut_shp=1, cut_x=100.0, cut_d=30.0, load_val=70.0, flanges=False)
        from apdl_pipeline.config import generate_web_apdl
        apdl = generate_web_apdl(cfg)
        res = run_ansys_batch(apdl, workdir, jobname="test_d30")
        disp = res.results["displacement"]
        mass = res.results["mass"]

    total_load = 70.0 * 200.0  # 14,000 N
    stiffness = total_load / disp
    efficiency = stiffness / mass

    print("=" * 70)
    print("STIFFNESS REGRESSION TEST (Circle D=30, X=100, q=70 N/mm, Flanges OFF)")
    print("=" * 70)
    print(f"Displacement:     {disp:.6f} mm")
    print(f"Mass:             {mass:.6f} kg")
    print(f"Total Load:       {total_load:.1f} N")
    print(f"Stiffness:        {stiffness:.2f} N/mm (Target: ~54,366 N/mm)")
    print(f"Efficiency:       {efficiency:.2f} N/mm/kg (Target: ~980,768 N/mm/kg)")

    stiff_err = abs(stiffness - 54366.19) / 54366.19 * 100.0
    eff_err = abs(efficiency - 980772.6) / 980772.6 * 100.0

    print(f"Stiffness Error:  {stiff_err:.4f}%")
    print(f"Efficiency Error: {eff_err:.4f}%")

    assert stiff_err < 0.1, f"Stiffness mismatch: {stiffness} vs 54366"
    assert eff_err < 0.1, f"Efficiency mismatch: {efficiency} vs 980768"

    print(">> REGRESSION TEST PASSED!")
    print("=" * 70)

    return {
        "disp": disp,
        "mass": mass,
        "stiffness": stiffness,
        "efficiency": efficiency,
        "passed": True
    }

if __name__ == "__main__":
    test_stiffness_regression()
