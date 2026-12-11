
# Wing-rib cutout project: v1 (in progress) vs v2 (new plan)

Review brief. Written 2026-12-11 from a long working chat plus `project_101.md` in the repo.
Repo: https://github.com/adityayargal/Automated-Wing-APDL

## 0. What the reviewer is asked to do

You are reviewing a student FEA course project that has two candidate plans. Please:

1. Check the facts in this file against the repo (provenance tags are in section 11).
2. Say whether v1 is defensible as a finished course project, and what the smallest fixes are.
3. Say whether any part of v2 is realistic in the time left.
4. Review the boundary-condition options in section 5.
5. Produce a day-by-day finish plan once the deadline is known (it is not known to the writer; see section 1).

Do not expand scope. Prefer fixes that reuse existing, verified code.

## 1. Context and constraints

- Course: Finite Element Analysis. Group project. Group size not confirmed (at least two people).
- **Title is fixed:** "Finite Element-Based Optimization of Lightening Cutouts in an Aircraft Wing Rib". Objectives can be reworded (3 to 4 allowed).
- Working objectives:
  1. Develop and validate a parametric FE model of a representative wing rib under appropriate structural loading.
  2. Investigate the effect of cutout shape, size and location on stress concentration and deformation (parametric study plus a dataset of FE results).
  3. Find the cutout configuration that minimises mass while meeting stress and deformation limits (optionally with an ML surrogate, verified by direct FEA).
  4. Compare baseline and optimised configurations on mass, max stress, deformation and structural efficiency.
- **Deadline: unknown.** On 2026-11-22 the student said "20 to 25 days max left", which points to roughly 12-17 December 2026. Confirm the real date first; it decides the recommendation.
- The student said on 2026-12-07 that time is short and the project feels too complex. The work was moved to a friend's laptop.
- Tools: ANSYS Mechanical APDL 2022 R1 (Windows), Python driven from Fedora WSL, `uv` package layout.

## 2. v1: what exists (the "going on" plan)

Model (from agent reports, with hand checks by the writer):

- 2D plane stress, PLANE183 with thickness. Web 200 x 70 mm, t = 1.5 mm, Al 2024-T3 (E 72 GPa, nu 0.33, rho 2.78e-9 t/mm3, yield 345 MPa).
- Flanges ON by default: top and bottom strips 4 mm tall, 3 mm thick (clear web 62 mm). Flange size is an assumed idealisation.
- Supports: both vertical edges fixed. Load: uniform line load on the top edge.
- **Load q = 94.51 N/mm, calibrated** so the largest circle (D = 45 at midspan) reaches 90% of the stress limit. It is a chosen design load, not derived from a regulation.
- Stress metric ("constraint metric"): max von Mises over nodes with 30 < x < 170 mm plus all cutout-boundary nodes. The 30 mm exclusion avoids stress singularities at the clamped corners.
- Limits: stress <= 230 MPa (345 / 1.5); displacement <= 1.25 x flanged-baseline displacement (0.3629 mm at q = 94.51).
- Linear static, so stress and displacement scale exactly with q; mass does not. Feasibility is computed after the runs and can be rescaled to any load.

Verification and validation done (numbers from agent reports unless marked):

| Check                                                               | Result                                                                                                   |
| ------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Baseline mass (analytic vs mesh element volumes)                    | 0.065052 kg, 0.0000% difference (flanged)                                                                |
| Beam-theory deflection, flanged baseline, q = 70                    | theory 0.2114 mm vs FE 0.2150 mm (1.7%); writer recomputed I = 55,959 mm4 and both deflection terms      |
| Mesh convergence, circle D = 30, flanged                            | cutout-boundary stress about 99.5 MPa, last step 0.04%                                                   |
| Mesh convergence, ellipse 60 x 20 at X = 100, flanged, q = 94.51    | 203.70 MPa, last step 0.22%                                                                              |
| Plate with hole (W = 120, d = 20) vs Peterson                       | Ktg FE 3.026 vs 3.086, 1.9% low; writer rechecked the formula                                            |
| Dataset vs position sweep (3 reproduction cases through the driver) | match to 4 decimals (same code path, so a consistency check, not independent physics)                    |
| Refined-mesh re-runs of 3 designs                                   | stress within 0.1-0.4% of dataset values                                                                 |
| Dataset audit by a separate tool (ChatGPT, with code)               | 155 rows, no NaN or duplicates, in bounds; mass, stiffness, efficiency, ligament recompute within 0.003% |
| Symmetry about midspan                                              | mirrored positions agree to under 0.1% (dataset sampled on X in [70, 100] only)                          |

Data and results:

- Dataset: circle 60 train + 5 test (D in [20, 42], X in [70, 100]); ellipse 80 train + 10 test (W in [25, 60], H in [20, 42], X in [70, 100]). 155 runs, 0 solver failures. Clearance rule: minimum ligament 10 mm.
- Feasible at q = 94.51: 57 of 155 (circles 38 of 65, ellipses 19 of 90).
- Position sweep: the feasible window shrinks as the hole grows (D = 30 feasible for X about 82.5-117.5 mm; D = 45 only within a few mm of midspan). Stress rises sharply towards the supports (transverse shear).
- **Preliminary optimum:** circle D = 42 mm at X = 100: mass 59.28 g (8.9% below the flanged baseline 65.05 g), constraint stress about 186 MPa (81% of the limit), displacement about 0.341 mm (17.5% above baseline), verified on a refined mesh (+0.12%). It is limited by the 10 mm clearance rule, not by stress. Best ellipse found: W = 36.79, H = 41.13, X = 95.62: 60.10 g (7.6% saved).
- Efficiency (stiffness / mass) is flat up to D about 20, then falls (about -1% at D = 30, -5% at 40, -9% at 45).
- Code (agent-reported names): `src/apdl_pipeline/` with `config.py`, `runner.py`, `stage_g_driver.py`, `evaluate_feasibility.py`, stage scripts, and CSV outputs (`circle_dataset_*.csv`, `ellipse_dataset_*.csv`, `feasibility_analysis.csv`, `position_sweep.csv`).

Remaining v1 work:

- ML surrogate: plan approved with changes (unified inputs W, H, X with circle = W = H; per-unit-load targets; GP and gradient-boosted trees; GP uncertainty for a conservative feasibility test; optimiser stage with ANSYS verification of the top 5; extra test points from the refined-mesh designs; 5-fold CV as the main metric; quadratic-regression benchmark). Not trained yet as far as the writer knows.
- Relative deflection criterion and re-optimising at each load (agreed, status of implementation unknown).
- Equal-area shape check (section 9) and the BC sensitivity (section 5).
- Report and slides.

## 3. v1: known limitations (all disclosed by the writer during the work)

1. The rib is an idealised rectangular web with flanges, not a real rib. A real rib source was never obtained.
2. The load is calibrated, not derived (a chosen design load case).
3. Clamped supports are stiffer than a real spar joint.
4. The stress metric excludes a 30 mm zone next to each support; the solid-baseline "max stress" (147 MPa at node (32, 36)) is a shear peak sitting on that cutoff, so it is not a like-for-like comparison with cutout-boundary stress.
5. Flange size (4 x 3 mm) is assumed.
6. Plane stress cannot show buckling. Thin ribs are often stability-critical. Writer's rough hand estimate for the **solid** web in shear with simply supported edges: tau_cr about 223 MPa (k about 5.7, b = 62, a = 200, t = 1.5) against an applied web shear of about 100 MPa at the supports (V = 9451 N over 93 mm2). A 42 mm hole will reduce this by an amount not computed. Unverified; it is a flag, not a result.
7. The optimum is bound-limited (clearance rule), so "optimal size" is partly a design-rule outcome.
8. The agent that ran the pipeline made transcription errors in prose summaries (e.g. quoted 208.62 MPa at X = 70.36, which did not exist in the data) and its latest summary header listed work that was not requested (data-validation class, hard-coded values removed, model updated). Check `git log --stat` since 2026-11-22.

## 4. v2: what is proposed (from `project_101.md`)

- Generic CS-23 light aircraft, formed sheet-metal inter-spar rib: NACA 2412, chord 1500 mm, spars at 20% and 65% chord, 15 mm bent flanges.
- SHELL181 shell model, static plus eigenvalue (linear) buckling.
- Loads derived from theory and regulation: air load (Schrenk spanwise, thin-airfoil chordwise) and crushing (Brazier) load. Day-1 finding in the document: crushing is about 3.9 x air load, so buckling governs, not yield.
- Day-1 numbers in the document (t = 0.8 mm, at limit load): lambda1 = 1.98 solid, 1.40 (3 holes), 1.26 (2 holes). Verification passed: mass under 0.01%, equilibrium exact, plate shear buckling within +0.96%. Document says provisional values in `src/rib_v2/reference.py` still need confirming.
- Three assumption problems the document itself raises: flange rotation restraint (lambda1 1.98 with ROTX = 0, 0.86 without), cantilever vs strut-braced wing, and the 250 MPa skin stress that sets the crushing load. Plan: about 12 sensitivity runs, then a professor checkpoint before any large dataset.
- Validation targets: NASA-CR-132548 (shear buckling of perforated plates), Kuhn NACA tests, Polagangu et al. (NAL) rib study.
- Surrogate: nondimensional and transferable across ribs along the span, trained on about 1,000-2,000 runs, validated on held-out ribs.
- Roadmap in the document: literature reading, sensitivity study, validation, professor feedback, hand calculations H2-H9, dataset, analysis, optimisation, ML, report. Most items are marked next or to do. The document's own study plan is 3-4 weeks part-time.

The document gives four reasons v1 was "superseded". Assessment:

| Reason given                                       | Fair?                                                                                   |
| -------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Load was back-calculated                           | Yes. It was calibrated and labelled a design load case. Not derived.                    |
| Stress check excluded a 30 mm zone at each support | Yes, to avoid corner singularities; documented. The cutout boundary is always included. |
| Not a rib geometry                                 | Yes. It is an idealised web with flanges.                                               |
| 2D plane stress cannot buckle                      | Yes. A true limitation of v1.                                                           |

All four were disclosed limitations. None invalidates v1 as a course FEA exercise, but each limits how strongly its conclusions can be stated.

## 5. Boundary conditions: v1, v2 and simplification options

| Item                 | v1 (as built)                                                     | v2 (per `project_101.md`)                                                                                         |
| -------------------- | ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Supports             | Both vertical edges fixed (UX = UY = 0), 2D so no rotations       | Spar joint (end rivet line): UY = UZ = 0, UX free except one node, rotations pinned (clamped as a sensitivity case) |
| Skin joint           | None (top edge loaded directly; flanges stiffen it)               | Cap rivet line: UZ = 0, ROTX = 0 (skin continuity), UY free, UX free                                                |
| Load                 | Uniform line load on the top edge as pressure on the flange strip | Air load (Schrenk + thin-airfoil shape) plus Brazier crushing, applied at the rivet line                            |
| Uncertainty handling | Disclosed only                                                    | Bounded by sensitivity runs: ROTX fixed/free/springs, wing type, skin stress, rib station                           |

The v2 document describes a fidelity ladder: (1) rib alone with rigid supports as the baseline sweep; (2) rib plus springs; (3) rib plus skin and spar strips for validation; (4) wing-box segment.

Simplification options:

| Option       | What it is                                                                                                                                                                   | Cost                                       | What it buys                                                                                                                                                                                                                                                                     |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| S0           | Keep v1 BCs as they are and state the limitation                                                                                                                             | none                                       | nothing new                                                                                                                                                                                                                                                                      |
| **S1** | v1 plus one BC sensitivity: replace the clamps with simply supported ends (UY = 0 at both ends, UX = 0 at one node), re-run the verified optimum and about 10 sample designs | about half a day                           | brackets the BC assumption: clamped (stiff) vs simply supported (compliant). Beam theory says midspan bending moment is about 3x higher when simply supported, so stress near midspan will change. Shows whether the conclusions (optimum near midspan, ellipse behaviour) hold. |
| S2           | v2 level 1 only (rigid supports on a shell rib, no skin strips)                                                                                                              | new geometry, shell model, buckling set-up | closest to v2 baseline                                                                                                                                                                                                                                                           |
| S3           | v2 with springs on the flange rotation                                                                                                                                       | S2 plus spring study                       | models the restraint                                                                                                                                                                                                                                                             |
| S4           | v2 with skin strips                                                                                                                                                          | large                                      | removes the assumption                                                                                                                                                                                                                                                           |

Proposed for v1: S1. It answers the strongest BC criticism cheaply, reuses verified code, and the linear scaling means stress and displacement for other loads need no new runs.

## 6. Side-by-side comparison

|                              | v1 (finish)                      | v2 (switch)                                       |
| ---------------------------- | -------------------------------- | ------------------------------------------------- |
| Model                        | 2D plane stress web with flanges | Formed shell rib, SHELL181                        |
| Physics                      | Strength (stress, stiffness)     | Stability (buckling) plus strength                |
| Load                         | Calibrated design load           | Derived from CS-23 theory (provisional values)    |
| BCs                          | Clamped edges, disclosed         | Spar and skin joints, bounded by sensitivity runs |
| Geometry realism             | Idealised web                    | Representative inter-spar rib                     |
| Verification                 | Done and reproducible            | Partly done (day 1)                               |
| Dataset                      | 155 runs done                    | 460 to 2,000 runs planned, not run                |
| ML                           | Plan approved, not trained       | Transferable surrogate planned                    |
| Validation vs literature     | Plate with hole only             | Planned (NASA-CR-132548, Kuhn)                    |
| Maps to the 4 objectives     | Yes, fully                       | Yes, but needs buckling-based wording             |
| Dependency on external input | None                             | Professor feedback loop in the roadmap            |

## 7. Effort and risk (writer's estimates)

- **v1 remaining:** ML (about 1 day with the agent plus review), equal-area check (about 1 hour), BC sensitivity S1 (about half a day), report and slides (2-3 days). About 4-6 working days.
- **v2 remaining:** learning and literature (document says 3-4 weeks part-time), sensitivity table (12 runs at about 35 s), validation replication (unknown, likely 1-3 days), waiting for a professor checkpoint, hand calculations, dataset (at 35 s per run: 460 runs is about 4.5 h, 2,000 runs about 19.5 h of compute), analysis, optimisation, ML with transfer test, report. At least 3-5 weeks part-time.
- If the deadline is within about 2 weeks, v2 cannot be finished; attempting it risks ending with neither plan complete.

## 8. Options and recommendation

- **A. Finish v1 as is.** Fastest. Weakness: the disclosed limitations stay open.
- **B. Switch to v2.** Stronger physics (buckling). Weakness: time, unverified provisional inputs, external dependency.
- **C. Finish v1 with targeted upgrades (recommended).** Add S1 (BC sensitivity), the equal-area shape check, the ML surrogate with the agreed changes, and a "limitations and future work" slide that presents v2 (buckling, derived loads, skin restraint) as the next step. Optionally add a hand or simple shell check of the v1 optimum for shear buckling.

Recommendation rule of thumb: choose B only if the deadline is at least about 5-6 weeks away **and** the professor specifically wants buckling. Otherwise choose C.

## 9. Proposed finish plan under option C

1. Confirm the deadline and that the repo reproduces on the current machine: re-run the D = 30, X = 75 case (expected constraint metric 275.21 MPa, flanges on, q = 94.51).
2. Audit: `git log --stat` since 2026-11-22; confirm the status column is `run_status` and feasibility lives in `feasibility_analysis.csv`.
3. Fix the load-sensitivity analysis: relative deflection criterion (displacement <= 1.25 x baseline at the same q), re-optimise at each load, find the load at which the optimum changes from clearance-limited to stress-limited.
4. S1 BC sensitivity.
5. Equal-area shape check: fixed cutout area about 700 mm2 at X = 100, circle plus ellipses with W/H = 0.6, 0.8, 1.25, 1.6 (relax the W >= 25 bound for this study). Compare with the claim in Ali et al., CFD Letters 13(11) 2021 that an ellipse gives lower stress than a circle at equal area. Report honestly if the model disagrees.
6. ML surrogate per the approved plan.
7. Optional: simple shear-buckling check of the v1 optimum.
8. Report and slides: flowchart, validation table, position-sweep plot, Pareto fronts, verification table, limitations and v2 as future work.

## 10. Review requests (numbered for easy replies)

1. Verify the facts in sections 2 and 3 against the repo. List discrepancies.
2. Is v1 defensible for an FEA course if the limitations are stated? What single change would most improve its defensibility?
3. Does S1 (pinned ends) change the optimum or the feasible window? Run it if cheap.
4. Is the stress metric (zone 30 < x < 170 plus cutout boundary) sound, and is there a better common metric for baseline vs optimised?
5. Review the ML plan in section 2 for leakage, small-sample risks and the stress-floor handling.
6. Audit `project_101.md` claims about v1 and the v2 numbers. Which are checkable?
7. Given the deadline (to be supplied), give a day-by-day plan and name what to cut first.

## 11. Provenance and caveats

- **[writer-verified]**: arithmetic rechecked in the chat (composite-section inertia and beam deflection, mass sums, Peterson Kt formula, dataset vs sweep interpolation).
- **[agent-reported]**: results printed by the coding agent that ran ANSYS; not independently re-run by the writer. The agent's prose has contained errors; trust CSVs and logs over summaries.
- **[third-party audit]**: the dataset CSV audit by ChatGPT, whose code was shown.
- **[from project_101.md]**: v2 claims and numbers, not checked by the writer.
- **[writer estimate]**: effort figures and the shear-buckling hand estimate.
- The v1 results used a placeholder rib; swapping in a real rib needs recalibrating the load, re-running convergence checks and the 155 runs (about an hour of compute if the web stays rectangular; a tapered or airfoil-shaped rib needs a new geometry generator).
