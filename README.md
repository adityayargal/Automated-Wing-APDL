# Automated-Wing-APDL

Automated ANSYS Mechanical APDL pipeline (Python driver) for parametric FE studies of lightening holes in aircraft wing-rib webs.

| Part | Status |
|---|---|
| **v1 (legacy)**: 2D plane-stress 200 × 70 mm clamped web with one circular/elliptical hole, 155-case LHS dataset | Complete, **audited, superseded**. Ported from WSL to native Windows. See [docs/AUDIT_legacy.md](docs/AUDIT_legacy.md) and [docs/legacy_errata.md](docs/legacy_errata.md). |
| **v2**: CS-23 NACA 2412 inter-spar formed rib, shell model, static + eigenvalue buckling, derived air + crushing loads | **Day 1 done** (model, loads, first verification). See [PLAN_v2_wing_rib.md](PLAN_v2_wing_rib.md), [docs/load_derivation.md](docs/load_derivation.md), [docs/verification_day1.md](docs/verification_day1.md). |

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

## v2 rib model

```powershell
uv run python -m rib_v2.loads                       # print derived load cases
uv run python -m rib_v2.run                         # one solid-web case (t = 0.8 mm, LC3 limit), ~35 s
uv run python -m rib_v2.verify.v2_shear_plate       # V2 shear-buckling benchmark
uv run python -m rib_v2.docs_gen                    # rebuild docs from data/v2_day1 (+ new runs if present)
```

In Python: `rib_v2.run.run_case(name, t_web, n_holes, r_d, case="LC3", level="limit")`. Each run writes
`runs/v2/<name>/results.json` (inputs, derived loads, mass, stresses, λ₁…λ₆, git commit).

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
PLAN_v2_wing_rib.md        v2 plan (current direction)
src/apdl_pipeline/         legacy v1 pipeline, ported to native Windows
legacy/results/            v1 artifacts: .inp, .err, results.txt, CSVs, plots (binaries excluded)
docs/AUDIT_legacy.md       technical audit of v1
docs/legacy_errata.md      corrections to numbers in the v1 README/PDF
docs/legacy/               original v1 README, stage notes, PDF report (unchanged)
runs/, outputs/            generated, git-ignored
```
