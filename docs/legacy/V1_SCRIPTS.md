# Version 1 scripts (superseded)

The first version of the project: a 2D rectangular web with one circular or elliptical hole. Why it was replaced: [audit](AUDIT_legacy.md), [corrections](legacy_errata.md).

Each is run with `uv run v1 <module>`:

| Module | Purpose | Notes |
|---|---|---|
| `stage_c` | Hole-edge mesh convergence (unflanged, q = 40) | |
| `stage_d` | Plate-with-hole benchmark | |
| `stage_e1` / `stage_e2` / `stage_e3` | First hole, diameter sweep, contours (unflanged) | `stage_e3` needs `runs/baseline.db`: first run `legacy/results/baseline.inp` in `runs/` |
| `stage_h` | Load calibration, unflanged (superseded) | |
| `stage_ellipse_conv` | Ellipse mesh study (unflanged) | |
| `part1_diagnosis`, `part3_flanges` | Governing-node diagnosis, caps on/off | |
| `stage_step2_flanges` | Capped baseline, convergence, recalibration → q = 94.51 | |
| `stage_ellipse_conv_flanges`, `stage_e_flanged_update` | Capped re-runs | |
| `stage_step3_position_sweep` | 36-case position sweep | |
| `stage_dataset_generator` | 155-case LHS dataset (`--circle` / `--ellipse`) | ~155 solves |
| `stage_update_status_and_feasibility` → `stage_pareto_optimum` | Feasibility + Pareto | Read CSVs from `outputs/`. To post-process without re-solving, copy the CSVs from `legacy/results/` into `outputs/`. |
| `stage_verify_refined`, `stage_reproduce_sweep` | Refined-mesh checks, re-runs | |

**Porting notes:** the original ran Python in WSL and called `ANSYS221.exe` through `/mnt/c`. The port:
- replaced `/mnt/c/ribtest` with `APDL_RUN_ROOT` and `/home/adii/APDL_API` with `APDL_OUT_ROOT`;
- removed `wslpath`, the `cp` mirroring and automatic git commits;
- stopped `stage_step2_flanges` from rewriting `config.py`.

Solver inputs (APDL text) are unchanged.

**Port verification (2026-11-30, ANSYS 2022 R1, native Windows):**
- `stage_d` reproduced K_t = 3.025732 exactly (6 s).
- `stage_reproduce_sweep` (capped web, q = 94.51: D30/X75, D45/X95, D20/X85) reproduced the original WSL-run constraint stresses 275.2115 / 228.3705 / 177.0913 MPa with 0.0000% difference.
