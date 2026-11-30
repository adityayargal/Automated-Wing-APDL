from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import csv
from pathlib import Path

def update_csv_status_to_run_status(csv_path: Path):
    """Rename 'status' column to 'run_status' in place."""
    if not csv_path.exists():
        print(f"File not found: {csv_path}")
        return
    with open(csv_path, "r", newline="") as f:
        reader = csv.reader(f)
        rows = list(reader)
    if not rows:
        return
    header = rows[0]
    if "status" in header:
        idx = header.index("status")
        header[idx] = "run_status"
        with open(csv_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        print(f"Updated {csv_path.name}: 'status' -> 'run_status' ({len(rows)-1} rows)")
    elif "run_status" in header:
        print(f"{csv_path.name} already has 'run_status'")

def create_feasibility_analysis_csv():
    """Create a separate analysis CSV with feasible column and margins without modifying solver outputs."""
    files = [
        ("circle", "train", (OUT_ROOT / "circle_dataset_train.csv")),
        ("circle", "test", (OUT_ROOT / "circle_dataset_test.csv")),
        ("ellipse", "train", (OUT_ROOT / "ellipse_dataset_train.csv")),
        ("ellipse", "test", (OUT_ROOT / "ellipse_dataset_test.csv")),
    ]
    
    STRESS_LIMIT = 230.0
    DISP_LIMIT = 0.3629
    
    analysis_rows = []
    
    for shape, split, fpath in files:
        with open(fpath, "r", newline="") as f:
            reader = csv.DictReader(f)
            for r in reader:
                run_st = r.get("run_status", r.get("status", "FAIL"))
                c_stress = float(r["constraint_metric"])
                disp = float(r["displacement"])
                
                is_stress_ok = (c_stress <= STRESS_LIMIT)
                is_disp_ok = (disp <= DISP_LIMIT)
                is_pass = (run_st == "PASS")
                feasible = is_pass and is_stress_ok and is_disp_ok
                
                stress_margin = STRESS_LIMIT - c_stress
                disp_margin = DISP_LIMIT - disp
                
                analysis_rows.append({
                    "shape": shape,
                    "split": split,
                    "inputs": r["inputs"],
                    "ligament": float(r["ligament"]),
                    "boundary_stress": float(r["boundary_stress"]),
                    "constraint_metric": c_stress,
                    "footprint_stress": float(r["footprint_stress"]),
                    "local_Kt": float(r["local_Kt"]),
                    "displacement": disp,
                    "mass": float(r["mass"]),
                    "stiffness": float(r["stiffness"]),
                    "efficiency": float(r["efficiency"]),
                    "run_status": run_st,
                    "stress_margin_MPa": stress_margin,
                    "disp_margin_mm": disp_margin,
                    "feasible": feasible
                })
                
    out_csv = (OUT_ROOT / "feasibility_analysis.csv")
    fieldnames = [
        "shape", "split", "inputs", "ligament", "boundary_stress", "constraint_metric",
        "footprint_stress", "local_Kt", "displacement", "mass", "stiffness", "efficiency",
        "run_status", "stress_margin_MPa", "disp_margin_mm", "feasible"
    ]
    with open(out_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(analysis_rows)
        
    print(f"\nCreated separate feasibility analysis CSV: {out_csv} ({len(analysis_rows)} total cases)")
    
    # Mirror to C:\ribtest
    import subprocess
    pass  # (ported) WSL mirror copy removed
    
    # Summary of feasibility
    n_total = len(analysis_rows)
    n_feas = sum(1 for r in analysis_rows if r["feasible"])
    n_infeas = n_total - n_feas
    circle_feas = sum(1 for r in analysis_rows if r["shape"] == "circle" and r["feasible"])
    ellipse_feas = sum(1 for r in analysis_rows if r["shape"] == "ellipse" and r["feasible"])
    
    print("=" * 70)
    print("FEASIBILITY ANALYSIS SUMMARY (q = 94.51 N/mm, Sy/1.5 = 230 MPa, Disp <= 0.3629 mm)")
    print("=" * 70)
    print(f"Total Evaluated Designs: {n_total}")
    print(f"Feasible Designs:        {n_feas} ({n_feas/n_total*100:.1f}%)")
    print(f"  - Circle Feasible:     {circle_feas} / 65 ({circle_feas/65*100:.1f}%)")
    print(f"  - Ellipse Feasible:    {ellipse_feas} / 90 ({ellipse_feas/90*100:.1f}%)")
    print(f"Infeasible Designs:      {n_infeas} ({n_infeas/n_total*100:.1f}%)")
    print("=" * 70)

def main():
    csv_paths = [
        (OUT_ROOT / "circle_dataset_train.csv"),
        (OUT_ROOT / "circle_dataset_test.csv"),
        (OUT_ROOT / "ellipse_dataset_train.csv"),
        (OUT_ROOT / "ellipse_dataset_test.csv"),
        (RUN_ROOT / "dataset/circle_dataset_train.csv"),
        (RUN_ROOT / "dataset/circle_dataset_test.csv"),
        (RUN_ROOT / "dataset/ellipse_dataset_train.csv"),
        (RUN_ROOT / "dataset/ellipse_dataset_test.csv"),
        (RUN_ROOT / "circle_dataset_train.csv"),
        (RUN_ROOT / "circle_dataset_test.csv"),
        (RUN_ROOT / "ellipse_dataset_train.csv"),
        (RUN_ROOT / "ellipse_dataset_test.csv"),
    ]
    print("Updating solver output CSVs: renaming 'status' to 'run_status'...")
    for p in csv_paths:
        update_csv_status_to_run_status(p)
        
    create_feasibility_analysis_csv()

if __name__ == "__main__":
    main()
