# Rib surrogate: method, checks and results

Status 2026-12-11: dataset, surrogate, validation and span optimisation are finished. The [README](../../README.md) has the summary and the presentation guide; this page has the detail.

## What it predicts
The rib between the spars (20% and 65% chord) of a NACA 2412 wing, with 0 to 3 circular holes. All inputs are ratios, so one model covers ribs of different size, thickness, stiffness and load.

| Input | Meaning | Range |
|---|---|---|
| t/h | web thickness / mean web depth | 0.0025 – 0.0110 |
| d/h | hole diameter / local depth | 0.20 – 0.60 |
| phi | crushing / (crushing + air load) | 0 – 0.92 |
| w_f/h | flange width / mean web depth | 0.07 – 0.125 |
| n | number of holes | 0, 1, 2, 3 |

Main output: the buckling number Λ = λ₁ P h / (E t³), where P = air load + crushing load per cap. Then λ₁ = Λ E t³ / (P h), and λ₁ ≥ 1 means no buckling at load P. Hole-edge stress and deflection are predicted the same way.

## Edge supports
The real skin joint lies between two classical limits, so both are modelled:
- **Hinged** web edge: lower bound, intended for design.
- **Clamped** web edge: upper bound.

Kuhn (NACA, June 1942) notes that fully clamped edges are unlikely in an actual structure. Cap loads act in the web plane.

**Superseded:** the day-1 model and `rivet_line_dataset.csv` put the load on the flange centre line. That off-centre load bent the web by up to about 30 thicknesses before buckling, which is outside the validity of linear buckling. They are kept only as a sensitivity study.

## Checks

| Check | Result |
|---|---|
| NASA CR-132548, plates with holes in shear (4 mm mesh) | within 3% of NASA's analysis; within 13% of NASA's physical tests |
| Solid web under crushing only, hinged | 0.7% above the closed form at mean depth, 19% above it at maximum depth |
| Solid web under crushing only, clamped | between the closed forms at maximum and mean depth |
| Mesh (4 / 2.8 / 2 mm, 8 cases), worst GCI | buckling 1.3%, deflection 1.2%, hole-edge stress 2.4% |
| All 640 runs | 0 failures; mass within 0.1% of geometry; reactions balance the loads |

![NASA validation](../../figures/v2_surrogate/nasa_validation.png)

## Surrogate accuracy
A Gaussian process trained on **one** rib size (chord 1500 mm, 280 runs per support). It was tested on 40 ribs per support with other chords (900–1900 mm), stiffnesses and loads.

| Buckling factor on unseen ribs | Mean error | Worst error |
|---|---|---|
| Hinged, with holes (30 ribs) | 0.62% | 2.4% |
| Hinged, solid (10) | 0.31% | 1.0% |
| Clamped, with holes (30) | 0.16% | 0.8% |
| Clamped, solid (10) | 0.05% | 0.2% |
| *Same model with raw mm and N inputs, hinged, with holes* | *52%* | *89%* |

![Unseen ribs](../../figures/v2_surrogate/parity_unseen_ribs.png)

All metrics: `data/v2_surrogate/surrogate_metrics.json`.

## Validation
From `uv run rib-validate`, buckling number Λ, ribs with holes. Full output: `data/v2_surrogate/validation.json`.

**Model comparison on unseen ribs (mean / worst error)**

| Model | Hinged | Clamped |
|---|---|---|
| Gaussian process | 0.62% / 2.40% | 0.16% / 0.79% |
| Gradient boosting, tuned by cross-validation | 3.00% / 7.93% | 2.58% / 8.38% |
| Quadratic fit | 7.42% / 19.55% | 6.41% / 18.46% |

**Training size (mean error on unseen ribs)**

| Runs | GP hinged | GB hinged | GP clamped | GB clamped |
|---|---|---|---|---|
| 30 | 4.10% | 10.08% | 3.04% | 11.52% |
| 60 | 2.49% | 7.29% | 1.56% | 7.54% |
| 120 | 1.07% | 4.60% | 0.32% | 4.18% |
| 180 | 0.82% | 3.57% | 0.21% | 2.80% |
| 240 | 0.62% | 3.20% | 0.16% | 2.32% |

**Safety margin.** The optimiser uses the prediction minus two standard deviations. Over 270 checks per edge condition, that estimate was still above ANSYS 7 times (hinged, worst 1.1%) and 8 times (clamped, worst 1.9%). The nominal 95% band holds 94% of cases.

**Stress tests: data deliberately left out of training (GP, mean / worst error)**

| Left out | Hinged | Clamped |
|---|---|---|
| All 2-hole ribs | 6.74% / 19.45% | 9.53% / 22.52% |
| Crushing share above 0.7 | 1.78% / 7.81% | 2.45% / 10.62% |
| Holes above 0.5 of depth | 1.99% / 8.81% | 1.54% / 5.10% |

So the model must be trained on every hole count it is used for. It copes better with small steps outside the load and hole-size ranges, but those are still not recommended.

## Lightest ribs along the span
From `uv run rib-optimise`: two wings (rectangular, and tapered with tip chord 0.6 of root), five stations, two load levels, two edge conditions. Requirement: λ₁ ≥ 1 using the two-standard-deviation low estimate.

- ANSYS re-solved all 80 chosen designs on a finer mesh (3 mm). Mean surrogate error 0.40%, worst 2.74%. Lowest λ₁ is 1.007, so none fails.
- Highest hole-edge stress is 32 MPa.

| Mass saved by holes (mean, range over 10 ribs) | Standard sheet thickness | Any thickness |
|---|---|---|
| Limit load, hinged | 8.8% (-3.2 to 16.9) | -0.7% (-1.5 to 1.3) |
| Limit load, clamped | 11.1% (2.3 to 16.9) | 2.9% (0.3 to 6.0) |
| Ultimate load, hinged | 6.3% (-3.9 to 15.2) | -0.8% (-1.6 to 0.8) |
| Ultimate load, clamped | 6.7% (-3.9 to 15.1) | 1.9% (-0.6 to 3.6) |

Negative means the solid rib is lighter. Plain holes mostly use up the spare strength left by rounding up to a standard sheet thickness. When thickness can be chosen freely, they save little or nothing. Every design: `data/v2_surrogate/designs.json`.

![Designs along the span](../../figures/v2_surrogate/span_designs.png)

## Effect of holes
Example at t/h = 0.005. Near the root (75% crushing), three holes of d/h = 0.6 leave about 58% of the solid web's buckling strength. Far outboard (5% crushing) they leave about 40%.

![Hole trend](../../figures/v2_surrogate/hole_size_trend.png)

## Limits
- Valid only for this airfoil, these spar positions, circular unflanged holes at mid-depth, and the ranges above.
- Transfer across size, stiffness and load follows from dimensional analysis. What the model learns is the effect of holes, thickness ratio, flange ratio and load mix.
- Linear buckling only: no imperfections, post-buckling, fatigue or fasteners. The optimised ribs sit just above λ₁ = 1, so a real design needs extra margin.
- Web thickness, rib spacing, spar positions, flange width and the 250 MPa cover stress are typical values that still need a proper source. Material strengths are typical values, not design allowables.

## Sources
- Grosskurth, White, Galaher, Thomas, *Shear Buckling of Square Perforated Plates*, [NASA CR-132548](https://ntrs.nasa.gov/citations/19750004292)
- Kuhn, *The Strength and Stiffness of Shear Webs with and without Lightening Holes*, [NACA, June 1942](https://ntrs.nasa.gov/citations/19930093371)
- Schrenk, [NACA TM 948](https://ntrs.nasa.gov/citations/19930094469) (span-wise lift; record checked, not read in full)
- [14 CFR 23.337](https://www.govinfo.gov/content/pkg/CFR-2011-title14-vol1/pdf/CFR-2011-title14-vol1-sec23-337.pdf) and [23.303](https://www.govinfo.gov/content/pkg/CFR-2011-title14-vol1/pdf/CFR-2011-title14-vol1-sec23-303.pdf), 2011 edition (load factor 3.8, safety factor 1.5)
- [METU AE462 project notes](http://www.ae.metu.edu.tr/~ae462/17/AE462_Term_Project_2017.pdf) (crushing-load formula; course notes, so cite a textbook as well)
