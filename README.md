# Automated-Wing-APDL

How large can the lightening holes in an aircraft wing rib be before the web buckles? This project answers that with ANSYS runs driven from Python, plus a machine-learning surrogate that predicts new ribs almost instantly.

## Status (2026-12-11)

| Part | Status |
|---|---|
| Rib model (NACA 2412, shell elements, static + buckling) | Done, checked against NASA tests, hand calculations and a mesh study |
| Dataset: 640 ANSYS runs, hinged and clamped web edge | Done, 0 failures |
| Surrogate using dimensionless ratios | Done: **0.6% mean error** (2.4% worst) on 30 unseen holed ribs with hinged edges |
| Lightest rib along the span | **Not run yet** (`rib_v2.optimise`) |
| v1: 2D rectangular web, 155 cases | Superseded, kept for reference |

**Start here:** [results and limits](docs/v2/surrogate_results.md). Also: [load derivation](docs/v2/load_derivation.md) · [project guide](docs/guide/PROJECT_GUIDE.md) · [background and concepts](docs/guide/project_101.md) · [v2 plan](docs/plans/PLAN_v2_wing_rib.md)

![Unseen ribs](figures/v2_surrogate/parity_unseen_ribs.png)

## Requirements

- Windows with **ANSYS Mechanical APDL 2022 R1** (any MAPDL version should work; set `ANSYS_EXE`)
- [uv](https://docs.astral.sh/uv/) (Python version pinned in `.python-version`, dependencies locked in `uv.lock`)
- git

## Setup

```powershell
git clone https://github.com/adityayargal/Automated-Wing-APDL.git
cd Automated-Wing-APDL
uv sync
```

Optional environment variables (defaults in [src/apdl_pipeline/paths.py](src/apdl_pipeline/paths.py)):

| Variable | Default | Meaning |
|---|---|---|
| `ANSYS_EXE` | `C:\Program Files\ANSYS Inc\v221\ansys\bin\winx64\ANSYS221.exe` | MAPDL executable |
| `APDL_RUN_ROOT` | `<repo>\runs` | Solver working directories (git-ignored) |
| `APDL_OUT_ROOT` | `<repo>\outputs` | CSVs/plots written by scripts (git-ignored) |

## Quick check (about 15 s): Peterson stress-concentration benchmark

```powershell
uv run python -m apdl_pipeline.stage_d
```

Expected: FE gross K_t = 3.0257 vs Peterson/Heywood 3.0858 (1.95%). This matches the original run in `legacy/results/stage_d/results.txt`.

**Port verification (2026-11-30, ANSYS 2022 R1, native Windows):**
- `stage_d` reproduced K_t = 3.025732 exactly (6 s).
- `stage_reproduce_sweep` (capped web, q = 94.51: D30/X75, D45/X95, D20/X85) reproduced the original WSL-run constraint stresses 275.2115 / 228.3705 / 177.0913 MPa with 0.0000% difference.

## v2: rib model and surrogate

Retrain and check from the committed data (no ANSYS needed):

```powershell
uv run pytest tests
uv run python -m rib_v2.surrogate                   # train, test on unseen ribs
```

With ANSYS:

```powershell
uv run python -m rib_v2.verify.nasa_cr132548        # compare with NASA plate tests
uv run python -m rib_v2.verify.mesh_check           # mesh study
uv run python -m rib_v2.verify.hand_crush           # compare with closed-form crushing
uv run python -m rib_v2.dataset 5                   # 640 runs, 5 at a time, ~25 min; skips finished cases
uv run python -m rib_v2.optimise                    # lightest rib along the span (not run yet)
```

`rib_v2.wing` prints the loads at each span station. `rib_v2.figures_surrogate` redraws the figures (its last one needs the optimiser results). The day-1 single-rib tools are `rib_v2.run`, `rib_v2.loads` and `rib_v2.verify.v2_shear_plate`.

## Legacy v1 scripts (run order of the original study)

Each is run with `uv run python -m apdl_pipeline.<module>`:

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

## Repository layout

```
src/rib_v2/            current work: geometry, loads, ANSYS model, dataset, surrogate, optimiser, verify/
src/apdl_pipeline/     v1 pipeline; also holds the ANSYS runner and paths that v2 uses
data/v2_surrogate/     dataset.csv (640 runs), accuracy metrics, NASA, mesh and hand checks
data/v2_day1/          first single-rib runs
figures/               plots
tests/                 checks that run without ANSYS
docs/v2/               results, load derivation, day-1 verification
docs/guide/            project guide and background
docs/plans/            v2 plan, boundary-condition review
docs/legacy/           v1 audit, corrections, original documents
legacy/results/        v1 inputs, logs, CSVs, plots
runs/, outputs/        generated, not in git
```
