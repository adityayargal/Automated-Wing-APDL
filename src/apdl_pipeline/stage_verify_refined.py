from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import subprocess
from pathlib import Path
from apdl_pipeline.config import WebModelConfig, generate_web_apdl
from apdl_pipeline.runner import run_ansys_batch
pass  # (ported) auto git commit removed

def run_verification():
    workdir = (RUN_ROOT / "mesh_verification")
    workdir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 90)
    print("STAGE: DIRECT MESH REFINEMENT VERIFICATION OF OPTIMAL & BOUNDARY DESIGNS")
    print("=" * 90)

    # 1. Best circle at X=100 (D=42)
    # First solve standard mesh
    cfg_c42_std = WebModelConfig(
        cut_shp=1, cut_x=100.0, cut_d=42.0,
        flanges=True, h_flange=4.0, thick_flange=3.0, load_val=94.51,
        esize_glb=2.0, esize_cut=1.4
    )
    res_c42_std = run_ansys_batch(
        generate_web_apdl(cfg_c42_std, title="BEST CIRCLE D=42 X=100 STD"),
        workdir / "circle_d42_x100_std",
        jobname="c42_std"
    )
    # Refined mesh
    cfg_c42_ref = WebModelConfig(
        cut_shp=1, cut_x=100.0, cut_d=42.0,
        flanges=True, h_flange=4.0, thick_flange=3.0, load_val=94.51,
        esize_glb=1.0, esize_cut=0.35
    )
    res_c42_ref = run_ansys_batch(
        generate_web_apdl(cfg_c42_ref, title="BEST CIRCLE D=42 X=100 REFINED"),
        workdir / "circle_d42_x100_ref",
        jobname="c42_ref"
    )

    # 2. Best Ellipse: W=36.79, H=41.13, X=95.62 (ellipse_train_010)
    # Dataset values: Constraint = 179.0963 MPa, Disp = 0.3285 mm
    cfg_e_best_ref = WebModelConfig(
        cut_shp=2, cut_x=95.62, cut_w=36.79, cut_h=41.13,
        flanges=True, h_flange=4.0, thick_flange=3.0, load_val=94.51,
        esize_glb=1.0, esize_cut=0.35
    )
    res_e_best_ref = run_ansys_batch(
        generate_web_apdl(cfg_e_best_ref, title="BEST ELLIPSE REFINED"),
        workdir / "ellipse_best_ref",
        jobname="ebest_ref"
    )

    # 3. Boundary Candidate: W=29.16, H=29.09, X=81.79 (ellipse_train_048)
    # Dataset values: Constraint = 230.1417 MPa, Disp = 0.3183 mm
    cfg_e_bnd_ref = WebModelConfig(
        cut_shp=2, cut_x=81.79, cut_w=29.16, cut_h=29.09,
        flanges=True, h_flange=4.0, thick_flange=3.0, load_val=94.51,
        esize_glb=1.0, esize_cut=0.35
    )
    res_e_bnd_ref = run_ansys_batch(
        generate_web_apdl(cfg_e_bnd_ref, title="BOUNDARY ELLIPSE REFINED"),
        workdir / "ellipse_bnd_ref",
        jobname="ebnd_ref"
    )

    cases = [
        {
            "name": "Best Circle (D=42, X=100)",
            "dataset_stress": res_c42_std.results["constraint_metric"],
            "dataset_disp": res_c42_std.results["displacement"],
            "ref_stress": res_c42_ref.results["constraint_metric"],
            "ref_disp": res_c42_ref.results["displacement"],
            "mass": res_c42_ref.results["mass"],
            "err_tail": res_c42_ref.err_tail,
            "job": "c42_ref"
        },
        {
            "name": "Best Ellipse (W=36.8, H=41.1, X=95.6)",
            "dataset_stress": 179.0963,
            "dataset_disp": 0.3285,
            "ref_stress": res_e_best_ref.results["constraint_metric"],
            "ref_disp": res_e_best_ref.results["displacement"],
            "mass": res_e_best_ref.results["mass"],
            "err_tail": res_e_best_ref.err_tail,
            "job": "ebest_ref"
        },
        {
            "name": "Boundary Design (W=29.2, H=29.1, X=81.8)",
            "dataset_stress": 230.1417,
            "dataset_disp": 0.3183,
            "ref_stress": res_e_bnd_ref.results["constraint_metric"],
            "ref_disp": res_e_bnd_ref.results["displacement"],
            "mass": res_e_bnd_ref.results["mass"],
            "err_tail": res_e_bnd_ref.err_tail,
            "job": "ebnd_ref"
        }
    ]

    print("\n" + "=" * 105)
    print(f"{'Design Candidate':<36} {'Dataset Stress':<16} {'Refined Stress':<16} {'Stress Diff %':<15} {'Dataset Disp':<14} {'Refined Disp':<14}")
    print("-" * 105)
    for c in cases:
        s_diff = abs(c['ref_stress'] - c['dataset_stress']) / c['dataset_stress'] * 100.0
        d_diff = abs(c['ref_disp'] - c['dataset_disp']) / c['dataset_disp'] * 100.0
        print(f"{c['name']:<36} {c['dataset_stress']:<16.4f} {c['ref_stress']:<16.4f} {s_diff:<15.2f}% {c['dataset_disp']:<14.4f} {c['ref_disp']:<14.4f}")
    print("=" * 105)

    print("\nANSYS Error Tails (.err):")
    for c in cases:
        print(f"--- {c['name']} ({c['job']}.err) ---")
        print(c['err_tail'].strip() if c['err_tail'].strip() else "(0 Errors, 0 Warnings)")

    # Git commit
    pass  # (ported) WSL mirror copy removed
    pass  # (ported) auto git commit removed
    return cases

if __name__ == "__main__":
    run_verification()
