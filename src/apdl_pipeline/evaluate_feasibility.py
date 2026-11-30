import argparse
import csv
import math
from pathlib import Path
from typing import List, Dict, Any

# Baseline reference deflection with flanges ON at calibrated load q = 94.51 N/mm
Q_CALIBRATED = 94.51  # N/mm
DELTA_BASELINE_CALIB = 0.290334  # mm (0.215044 mm at q=70 * 94.51/70)

def evaluate_feasibility(
    csv_input: Path,
    stress_limit: float = 230.0,
    deflection_limit: float = None,
    deflection_factor: float = 1.25,
    q_new: float = None,
    csv_output: Path = None
) -> List[Dict[str, Any]]:
    """
    Evaluate structural feasibility of cutout designs without re-running FEA.
    Optionally rescales stress and displacement linearly to any design load q_new (factor q_new / 94.51).
    Mass remains unchanged.
    """
    load_scale = (q_new / Q_CALIBRATED) if q_new is not None else 1.0
    effective_q = q_new if q_new is not None else Q_CALIBRATED

    if deflection_limit is None:
        deflection_limit = deflection_factor * DELTA_BASELINE_CALIB * load_scale

    if not csv_input.exists():
        raise FileNotFoundError(f"Input CSV not found: {csv_input}")

    rows = []
    with open(csv_input, "r") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)

    evaluated = []
    for r in rows:
        status = r.get("status", "FAIL")
        try:
            raw_c_metric = float(r.get("constraint_metric", "nan"))
            c_metric = raw_c_metric * load_scale
        except ValueError:
            c_metric = float("nan")

        try:
            raw_disp = float(r.get("displacement", "nan"))
            disp = raw_disp * load_scale
        except ValueError:
            disp = float("nan")

        try:
            raw_b_stress = float(r.get("boundary_stress", "nan"))
            b_stress = raw_b_stress * load_scale
        except ValueError:
            b_stress = float("nan")

        if status == "PASS" and not math.isnan(c_metric) and not math.isnan(disp):
            stress_pass = c_metric <= stress_limit
            disp_pass = disp <= deflection_limit
            is_feasible = stress_pass and disp_pass
            stress_margin_pct = (stress_limit - c_metric) / stress_limit * 100.0
            disp_margin_pct = (deflection_limit - disp) / deflection_limit * 100.0
        else:
            stress_pass = False
            disp_pass = False
            is_feasible = False
            stress_margin_pct = float("nan")
            disp_margin_pct = float("nan")

        item = dict(r)
        if q_new is not None:
            item["q_eval"] = f"{effective_q:.2f}"
            item["constraint_metric_rescaled"] = f"{c_metric:.4f}"
            item["displacement_rescaled"] = f"{disp:.6f}"
            item["boundary_stress_rescaled"] = f"{b_stress:.4f}"
        item["stress_pass"] = "PASS" if stress_pass else "FAIL"
        item["disp_pass"] = "PASS" if disp_pass else "FAIL"
        item["feasible"] = "FEASIBLE" if is_feasible else "INFEASIBLE"
        item["stress_margin_pct"] = stress_margin_pct
        item["disp_margin_pct"] = disp_margin_pct
        evaluated.append(item)

    print("=" * 115)
    print(f"FEASIBILITY EVALUATION REPORT (Post-Processing at q = {effective_q:.2f} N/mm, Scale = {load_scale:.4f})")
    print(f"Stress Limit: {stress_limit:.1f} MPa | Deflection Limit: {deflection_limit:.4f} mm ({deflection_factor:.2f}x Baseline)")
    print("=" * 115)
    print(f"{'Shape':<9} {'Inputs':<24} {'Constraint':<12} {'Stress Margin':<15} {'Disp':<10} {'Disp Margin':<15} {'Feasible?':<12}")
    print("-" * 115)
    for e in evaluated:
        c_val = float(e.get("constraint_metric_rescaled", e['constraint_metric'])) if e['status'] == 'PASS' else float("nan")
        d_val = float(e.get("displacement_rescaled", e['displacement'])) if e['status'] == 'PASS' else float("nan")
        c_str = f"{c_val:.1f} MPa" if not math.isnan(c_val) else "N/A"
        sm_str = f"{e['stress_margin_pct']:+.1f}%" if not math.isnan(e['stress_margin_pct']) else "N/A"
        d_str = f"{d_val:.4f} mm" if not math.isnan(d_val) else "N/A"
        dm_str = f"{e['disp_margin_pct']:+.1f}%" if not math.isnan(e['disp_margin_pct']) else "N/A"
        print(f"{e['shape']:<9} {e['inputs']:<24} {c_str:<12} {sm_str:<15} {d_str:<10} {dm_str:<15} {e['feasible']:<12}")
    print("=" * 115)

    if csv_output is not None:
        fieldnames = list(evaluated[0].keys())
        with open(csv_output, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in evaluated:
                writer.writerow(row)
        print(f"Feasibility evaluation saved to {csv_output}")

    return evaluated

def main():
    parser = argparse.ArgumentParser(description="Evaluate Cutout Feasibility from Results CSV")
    parser.add_argument("--csv", type=str, default=str(OUT_ROOT / "stage_g_test_results.csv"), help="Path to input CSV")
    parser.add_argument("--stress-limit", type=float, default=230.0, help="Allowable von Mises stress limit (MPa)")
    parser.add_argument("--deflection-limit", type=float, default=None, help="Explicit displacement limit (mm)")
    parser.add_argument("--deflection-factor", type=float, default=1.25, help="Displacement limit as factor of baseline (default: 1.25)")
    parser.add_argument("--q-new", type=float, default=None, help="Rescale results linearly to any design load q_new (N/mm)")
    parser.add_argument("--out", type=str, default=str(OUT_ROOT / "feasibility_report.csv"), help="Path to save annotated CSV")
    args = parser.parse_args()

    evaluate_feasibility(
        csv_input=Path(args.csv),
        stress_limit=args.stress_limit,
        deflection_limit=args.deflection_limit,
        deflection_factor=args.deflection_factor,
        q_new=args.q_new,
        csv_output=Path(args.out)
    )

if __name__ == "__main__":
    main()
