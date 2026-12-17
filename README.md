# Finite Element-Based Optimization of Lightening Cutouts in an Aircraft Wing Rib

**The question:** how big can the holes in a wing rib be before its thin web buckles, and how much weight do they really save?

**Our answer, in one minute:**
1. We modelled a sheet-metal wing rib in ANSYS and checked the method against NASA tests and hand calculations.
2. We ran 640 rib designs automatically, with no failures.
3. We trained a machine-learning model on **one** rib size, using ratios instead of raw dimensions. It predicts ribs of **other** sizes to within 0.6% on average, in milliseconds instead of about 10 seconds.
4. We used it to find the lightest rib at five stations along two wings, then confirmed all 80 designs in ANSYS. None buckles below its load.

![The rib model](figures/rib_schematic.png)

**For the team:** [project guide (PDF, 37 pages)](docs/presentation/Wing_Rib_Project_Guide.pdf) explains everything from the basics · [overview slides (PowerPoint, 25 slides)](docs/presentation/Wing_Rib_Project_Explained.pptx) with speaker notes · [FEM EL submission deck (PowerPoint, 32 slides)](docs/presentation/Wing_Rib_FEM_EL_Presentation.pptx) · [ANSYS plots](docs/presentation/ansys/) · [what each source backs](docs/SOURCES.md)

**Jump to:** [Findings](#key-findings) · [Recreate it](#recreate-the-project) · [Parameters](#important-parameters) · [Results](#results) · [Presentation guide](#presentation-guide) · [Limits](#limits-say-these-before-you-are-asked)

## Key findings

| # | Finding | Evidence |
|---|---|---|
| 1 | **Buckling limits the rib, not strength.** | Hole-edge stress is at most 32 MPa in every final design. Typical yield is 345 MPa. |
| 2 | **How the skin holds the web edge matters most.** | A clamped edge resists crushing about 3.2 times better than a hinged one. We design to hinged, the cautious case. |
| 3 | **The load changes along the wing.** | Near the root, crushing from wing bending dominates (2,644 N against 570 N of air load). Near the tip it vanishes. |
| 4 | **Several large holes are costly.** | Three holes of 0.6 × depth remove 42% of buckling strength near the root and 60% near the tip. |
| 5 | **Plain holes save weight mainly because sheet comes in fixed thicknesses.** | Average saving is 8.8% with standard sheet, but about zero (-0.7%) if any thickness could be ordered. The holes use up spare margin. |
| 6 | **Ratios are what make the surrogate transfer.** | Error on unseen ribs: 0.6% with ratios, 52% with raw mm and N. |
| 7 | **The Gaussian process beats gradient boosting here.** | 0.6% against 3.0% mean error, after tuning the boosting model. |

Numbers are for the hinged edge at limit load unless stated.

## Recreate the project

**You need:** Windows, [git](https://git-scm.com), [uv](https://docs.astral.sh/uv/). For the ANSYS steps, also ANSYS Mechanical APDL (we used 2022 R1). uv installs the right Python and packages.

```powershell
git clone https://github.com/adityayargal/Automated-Wing-APDL.git
cd Automated-Wing-APDL
uv sync
```

If ANSYS is not at `C:\Program Files\ANSYS Inc\v221\ansys\bin\winx64\ANSYS221.exe`, set its path first:

```powershell
$env:ANSYS_EXE = "D:\path\to\ANSYS221.exe"
```

### Without ANSYS (uses the saved results)

| Step | Command | What it does | Time |
|---|---|---|---|
| 1 | `uv run pytest tests` | Checks the saved data and designs | 5 s |
| 2 | `uv run rib-loads` | Prints the loads at each span station | 2 s |
| 3 | `uv run rib-surrogate` | Trains the surrogate and tests it on unseen ribs | 1.5 min |
| 4 | `uv run rib-validate` | Compares models, training size, safety and weak spots | 2.5 min |
| 5 | `uv run rib-figures` | Redraws the result figures | 5 s |
| 6 | `uv run rib-predict` | Predicts any rib you describe | 3 s after step 3 |

### With ANSYS (full rebuild, in order)

| Step | Command | What it does | Time |
|---|---|---|---|
| 1 | `uv run rib-plate` | Solid plate in shear against the textbook formula | 15 s |
| 2 | `uv run rib-nasa` | Plates with holes against NASA's analysis and tests | 1 min |
| 3 | `uv run rib-handcalc` | Solid rib under crushing against hand calculation | 20 s |
| 4 | `uv run rib-mesh` | Mesh study | 1.5 min |
| 5 | `uv run rib-dataset` | The 640 runs, five at a time (`--workers 5`) | 20–25 min |
| 6 | `uv run rib-surrogate` | Trains the surrogate | 1.5 min |
| 7 | `uv run rib-validate` | Validates it | 2.5 min |
| 8 | `uv run rib-optimise` | Finds the lightest ribs and confirms them in ANSYS | 5 min |
| 9 | `uv run rib-figures` | Redraws the figures | 5 s |
| 10 | `uv run rib-ansys-plots` | ANSYS's own plots of the worked example: mesh, stress, deflection, buckling (`docs/presentation/ansys/`) | 1 min |

`rib-mesh` and `rib-dataset` skip cases that are already saved. To truly re-run them, first delete `data/v2_surrogate/mesh_check.csv` or `data/v2_surrogate/dataset.csv`. After a new dataset, also delete `outputs/surrogate.joblib` or run `rib-surrogate` again.

### Live demo for the presentation

Predict a rib, then let ANSYS check the prediction in front of the audience (about 20 s):

```powershell
uv run rib-predict --chord 1620 --t 1.016 --holes 3 --dh 0.56 --air 582 --crush 1167 --ansys
```

**On a new computer, run `uv run rib-surrogate` beforehand.** Otherwise the first prediction stops to train the model for about 1.5 minutes.

Expected: hinged buckling factor 1.020 predicted, 1.028 from ANSYS. `uv run rib-predict --help` lists the options. It warns you when a rib is outside the trained range.

## Important parameters

### Rib and material

| Parameter | Value | Where it comes from |
|---|---|---|
| Airfoil | NACA 2412 | Standard light-aircraft section |
| Training chord | 1500 mm | Typical value |
| Spars | 20% and 65% of chord (rib length 675 mm) | Typical value, **needs a source** |
| Rib depth | 122 mm (rear) to about 178 mm (deepest), mean 162 mm | From the airfoil |
| Web thickness, t | 0.51, 0.64, 0.81, 1.02, 1.27, 1.60, 2.03 mm | Sheet sizes 0.020 to 0.080 in; choice **needs a source** |
| Flange width | 15 mm | Typical value, **needs a source** |
| Holes | 0 to 3, circular, at mid-depth | Design choice |
| Hole size, d/h | 0.20 to 0.60 of local depth | Range tested by NASA CR-132548 |
| Material | Al 2024-T3: E = 72.4 GPa, ν = 0.33, ρ = 2780 kg/m³ | Handbook values |
| Yield / ultimate | 345 / 483 MPa | Typical values, not design allowables |

### Aircraft and loads

| Parameter | Value | Where it comes from |
|---|---|---|
| Aircraft | 1100 kg, 16.2 m² wing, 11 m span, cantilever | Typical 4-seat light aircraft |
| Load factor | 3.8 limit, 5.7 ultimate | 14 CFR 23.337, 23.303 (2011 edition) |
| Lift along the span | Schrenk's method | NACA TM 948 |
| Air load share between spars | 38.5% of the section lift | Thin-airfoil theory |
| Upper / lower split | 70% / 30% | Assumption |
| Crushing load per unit width | M² z t s / (E I²) | Course notes (METU AE462), matches our derivation |
| Rib spacing, s | 350 mm | Typical value, **needs a source** |
| Skin stress at ultimate | 250 MPa | Assumption, **needs a source** |

Crushing grows with the **square** of the load factor, so ultimate crushing is 2.25 times limit crushing, not 1.5 times.

### ANSYS model

| Item | Setting |
|---|---|
| Element | SHELL181, full integration |
| Analysis | Linear static, then linear (eigenvalue) buckling |
| At the spars | No vertical or sideways movement |
| Top and bottom web edges | Held sideways. **Hinged** = free to rotate (lower bound). **Clamped** = cannot rotate (upper bound) |
| Loads | In the plane of the web, along its top and bottom edges |
| Mesh | 4 mm, finer around holes (about 8,000 elements) |

### Surrogate inputs and output

| Symbol | Meaning | Trained range |
|---|---|---|
| t/h | Web thickness / mean depth | 0.0025 – 0.0110 |
| d/h | Hole diameter / local depth | 0.20 – 0.60 |
| φ | Crushing / (crushing + air load) | 0 – 0.92 |
| w/h | Flange width / mean depth | 0.07 – 0.125 |
| n | Number of holes | 0, 1, 2, 3 |
| **Λ** | **Output: λ P h / (E t³)** | |

λ is the buckling factor: the rib buckles at λ times the applied load, so **λ ≥ 1 is safe**. P is the air load plus the crushing load. To get λ for any rib: predict Λ, then λ = Λ E t³ / (P h). NASA used a number of the same form for its plates.

## Results

### Is the ANSYS method right?

| Check | Result |
|---|---|
| NASA plates with holes, their analysis | Within 3% at every hole size |
| NASA plates with holes, their **physical tests** | Within 13% |
| Solid plate in shear, textbook formula | +1.0% on the finest mesh |
| Solid rib, crushing only, hand calculation | Hinged: +0.7%. Clamped: inside the hand-calculated range |
| Mesh error estimate (GCI), worst of 8 cases | 1.3% on buckling, 2.4% on hole stress |
| 640 dataset runs | 0 failures, forces balance, mass within 0.1% |

![NASA validation](figures/v2_surrogate/nasa_validation.png)

### Is the surrogate right?

Trained on 280 runs per edge condition, all at 1500 mm chord. Tested on ribs with chords of 900 to 1900 mm and different stiffness and load.

| Model (hinged, ribs with holes) | Mean error | Worst error |
|---|---|---|
| **Gaussian process, ratios** | **0.6%** | **2.4%** |
| Gradient boosting, tuned, ratios | 3.0% | 7.9% |
| Quadratic fit, ratios | 7.4% | 19.6% |
| Gaussian process, raw mm and N | 52% | 89% |

![Model comparison](figures/v2_surrogate/model_comparison.png)

- **Training size:** 120 runs already give about 1% error.
- **Safety:** designs use the prediction minus two standard deviations. In 270 hinged checks that was slightly unsafe 7 times, by at most 1.1%.
- **Weak spot:** it must see every hole count. Trained without any 2-hole ribs, it misses them by 6.7% on average and 19% at worst.

![Unseen ribs](figures/v2_surrogate/parity_unseen_ribs.png)

### What do holes cost?

Buckling strength left, compared with a solid web (hinged, t/h = 0.005):

| Holes | d/h | Near the root (75% crushing) | Near the tip (5% crushing) |
|---|---|---|---|
| 1 | 0.4 | 79% | 79% |
| 1 | 0.6 | 66% | 75% |
| 3 | 0.4 | 73% | 61% |
| 3 | 0.6 | 58% | 40% |

![Effect of hole size](figures/v2_surrogate/hole_size_trend.png)

### The lightest ribs

Limit load, hinged edge, standard sheet thickness. λ is the value confirmed by ANSYS.

| Wing | Station | Solid rib | Best rib with holes | λ | Mass saved |
|---|---|---|---|---|---|
| Rectangular | 10% | 1.27 mm, 458 g | 1.27 mm, 3 holes of 0.48, 408 g | 1.03 | 10.8% |
| | 30% | 1.02 mm, 366 g | 1.02 mm, 2 holes of 0.50, 337 g | 1.02 | 7.9% |
| | 50% | 0.81 mm, 293 g | 0.81 mm, 3 holes of 0.60, 243 g | 1.13 | 16.9% |
| | 70% | 0.51 mm, 183 g | 0.51 mm, 1 hole of 0.60, 172 g | 1.15 | 6.0% |
| | 85% | 0.51 mm, 183 g | 0.51 mm, 3 holes of 0.42, 168 g | 1.05 | 8.3% |
| Tapered | 10% | 1.02 mm, 511 g | Solid is lighter | 1.02 | none |
| | 30% | 1.02 mm, 436 g | 1.02 mm, 3 holes of 0.56, 370 g | 1.03 | 15.0% |
| | 50% | 0.64 mm, 229 g | 0.64 mm, 3 holes of 0.28, 220 g | 1.02 | 3.7% |
| | 70% | 0.51 mm, 151 g | 0.51 mm, 3 holes of 0.42, 139 g | 1.03 | 8.1% |
| | 85% | 0.51 mm, 129 g | 0.51 mm, 3 holes of 0.56, 111 g | 1.08 | 14.1% |

Station is the distance from the root as a share of the half-span. Clamped-edge and ultimate-load designs are in [designs.json](data/v2_surrogate/designs.json).

![Designs along the span](figures/v2_surrogate/span_designs.png)

## Presentation guide

### How the work meets the objectives

| Objective | Where it is met |
|---|---|
| Build and validate a parametric FE model | NASA, hand-calculation and mesh checks |
| Study the effect of cutouts | 640 runs; strength left against hole size, number and load mix |
| Minimise mass within limits | Span optimisation with the surrogate, confirmed in ANSYS |
| Compare baseline and optimised ribs | Solid against holed rib at each station |

### Suggested slides

| # | Slide | Say this | Show |
|---|---|---|---|
| 1 | The question | Holes save weight but weaken a thin web. How far can we go? | Title and rib photo or schematic |
| 2 | The rib and its loads | Air lifts the rib; wing bending squeezes it. Near the root, squeezing wins. | `rib_schematic.png` |
| 3 | The model | Shell elements, buckling analysis, two edge conditions that bracket reality | Parameter table |
| 4 | Can you trust it? | We matched NASA's analysis within 3% and its tests within 13% | `nasa_validation.png` |
| 5 | Ratios | Describe ribs by ratios and one small dataset covers every size | Λ definition |
| 6 | The surrogate | 0.6% error on ribs it never saw; better than gradient boosting | `parity_unseen_ribs.png`, `model_comparison.png` |
| 7 | What holes cost | Three large holes near the tip leave only 40% of the strength | `hole_size_trend.png` |
| 8 | Lightest ribs | 8.8% average saving, all 80 designs confirmed | `span_designs.png` |
| 9 | The surprise | With any thickness available, plain holes save almost nothing | Finding 5 |
| 10 | Limits and next steps | Read out the limits below; next step is flanged holes | Limits list |

If there is time, run the live demo after slide 6.

### Questions you may get

**Why buckling and not stress?** Stress at the hole edge is at most 32 MPa, about a tenth of yield. The web folds long before it yields.

**Why hinged and clamped?** The skin joint is neither. These are the two limits, so the real rib lies between them. Kuhn (NACA, 1942) notes that fully clamped edges are unlikely in a real structure, so we design to hinged.

**Why does crushing depend on the square of the load?** Bending raises both the skin force and the wing's curvature. Their product squeezes the rib.

**Isn't the test on other sizes guaranteed by theory?** The size, stiffness and load scaling is exact physics, yes. What the model learns is the effect of holes, thickness ratio, flange ratio and load mix, and every test rib had new values of these.

**Why use machine learning if one run takes 10 seconds?** The optimiser compared about 325,000 combinations of design, load and edge condition. That would take over a week in ANSYS, even five runs at a time. The surrogate did it in under a minute.

**Why a Gaussian process?** It suits small, smooth datasets, gives an error estimate with each prediction, and was about five times more accurate than gradient boosting here.

**Why does the physical test differ by up to 13%?** NASA's own analysis differs from its tests by a similar amount. Real plates are not perfectly flat or perfectly clamped.

**Why do holes save so little if thickness is free?** The web has to be made thicker to win back the lost strength, and that adds back the weight. NASA's report also found only a slight saving for a plate with a hole.

**Why do real ribs have holes, then?** Sheet comes in fixed thicknesses, holes give access for cables and pipes, and real holes usually have bent edges that stiffen the web. We did not model bent edges.

**What changed from version 1?** It was a flat 2D rectangle with an assumed load and could not buckle. See the [audit](docs/legacy/AUDIT_legacy.md).

## Limits (say these before you are asked)

- Valid only for this airfoil, these spar positions, plain circular holes at mid-depth and the trained ranges.
- Linear buckling only. Real ribs have dents, rivets and fatigue, so a real design needs extra margin: ours sit just above λ = 1.
- The wing and loads are a representative example, not a specific aircraft.
- Values marked **needs a source** are typical figures. Find a reference for each before the final report.
- Skin and spars are represented by supports, not modelled. Twisting loads are not included.

**Next step:** holes with bent (flanged) edges, which real ribs use.

## Repository layout

```
src/rib_v2/            rib geometry, loads, ANSYS model, dataset, surrogate, optimiser, checks
src/apdl_pipeline/     version 1 scripts; also the ANSYS runner that version 2 uses
data/v2_surrogate/     dataset.csv (640 runs), accuracy, validation, final designs
figures/               all figures
tests/                 checks that run without ANSYS
docs/v2/               detailed results, load derivation, day-1 checks
docs/guide/            project guide and background reading
docs/plans/            original plan, boundary-condition review
docs/presentation/     project guide (PDF), overview and FEM EL slides (PowerPoint), ANSYS plots
docs/SOURCES.md        every source: what was taken from it and where it is used
docs/legacy/           version 1: audit, corrections, scripts, original documents
legacy/results/        version 1 raw results
```

**Read more:** [detailed results](docs/v2/surrogate_results.md) · [load derivation](docs/v2/load_derivation.md) · [project guide](docs/guide/PROJECT_GUIDE.md) · [background and concepts](docs/guide/project_101.md) · [version 1 scripts](docs/legacy/V1_SCRIPTS.md)

## Sources

Full list, with what each source backs and what is still assumed: [docs/SOURCES.md](docs/SOURCES.md). The crushing (Brazier) load is backed by our own beam-bending derivation and the METU notes only; the Polagangu et al. (NAL) rib paper could not be downloaded and nothing was taken from it.


- Grosskurth, White, Galaher, Thomas, *Shear Buckling of Square Perforated Plates*, [NASA CR-132548](https://ntrs.nasa.gov/citations/19750004292)
- Kuhn, *The Strength and Stiffness of Shear Webs with and without Lightening Holes*, [NACA, June 1942](https://ntrs.nasa.gov/citations/19930093371)
- Schrenk, *A Simple Approximation Method for Obtaining the Spanwise Lift Distribution*, [NACA TM 948](https://ntrs.nasa.gov/citations/19930094469) (record checked, not read in full)
- [14 CFR 23.337](https://www.govinfo.gov/content/pkg/CFR-2011-title14-vol1/pdf/CFR-2011-title14-vol1-sec23-337.pdf) and [23.303](https://www.govinfo.gov/content/pkg/CFR-2011-title14-vol1/pdf/CFR-2011-title14-vol1-sec23-303.pdf), 2011 edition
- [METU AE462 project notes](http://www.ae.metu.edu.tr/~ae462/17/AE462_Term_Project_2017.pdf) (crushing load; course notes, so cite a textbook as well)
