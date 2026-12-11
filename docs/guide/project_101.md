# Project 101: understanding the wing rib project from the ground up

> **Update (2026-12-11):** this document describes the day-1 model, which put the load on the flange rivet line. The final model loads the web in its own plane and solves both hinged and clamped edges. See the [README](../../README.md) and [results](../v2/surrogate_results.md).

*Exported from the planning discussion (Dec 2026). Companion documents in this repo:*
[PLAN_v2_wing_rib.md](../plans/PLAN_v2_wing_rib.md) *(plan)*, [PROJECT_GUIDE.md](PROJECT_GUIDE.md) *(loads, boundary conditions, FE concepts)*, [docs/load_derivation.md](../v2/load_derivation.md), [docs/verification_day1.md](../v2/verification_day1.md).

**Contents**
1. Where the project stands
2. The three assumption problems and how to resolve them
3. Using published papers as proof of concept
4. Reading list: papers closest to our project
5. What software earlier work used
6. Loads, boundary conditions and roadmap (summary)
7. Pen-and-paper worksheet: what we must decide
8. Can the surrogate optimise other ribs?
9. The nondimensional trick, with examples
10. Study plan: concepts to master, with diagram resources
11. Source list

---

## 1. Where the project stands

- **v1 (legacy, audited):** 2D plane-stress clamped rectangle (200 × 70 mm) with one hole, solved in ANSYS APDL via Python; 155-case dataset.
  - Superseded because the load was back-calculated, the stress check excluded a 30 mm zone at each support, it wasn't a rib geometry, and **2D plane stress cannot buckle**.
- **v2 (current):** formed sheet-metal **inter-spar rib** of a generic CS-23 light aircraft. NACA 2412, chord 1500 mm, spars at 20% and 65% chord, 15 mm bent flanges, SHELL181 shell model, static + eigenvalue buckling.
  - Loads derived from the regulation and theory: air load (Schrenk spanwise + thin-airfoil chordwise) plus crushing (Brazier) load.
- **Day-1 findings:** crushing load ≈ 3.9 × air load, so it governs. Buckling, not yield, limits the design.
  - λ₁ (buckling load factor at limit load, t = 0.8 mm): 1.98 solid, 1.40 (3 holes), 1.26 (2 holes).
  - Verification passed: mass < 0.01%, equilibrium exact, plate shear buckling +0.96%.
- **Provisional values** in `src/rib_v2/reference.py` must be confirmed via the worksheet in Section 7.

---

## 2. The three assumption problems and how to resolve them

### The underlying problem
The model works, but λ₁ depends heavily on inputs we **chose** rather than derived or measured. The crushing load is the main lever:

**W_crush = 2 · σ_skin · M · s / (E · h²)**

It scales directly with the skin stress σ_skin and the bending moment M, and both are assumptions. If a professor rejects one of them, every result built on it, including a large dataset, is rejected too.

### Problem 1: flange rotation restraint (ROTX = 0)
- **What:** we stop the cap flanges from rotating about the chord direction. Reason: the skin continues over the rib into equal bays, so by symmetry its spanwise slope at the rib is zero.
- **Why it's a problem:** it's the biggest modelling choice (λ₁ 1.98 with it, 0.86 without). Real skin and rivets are not perfectly rigid, so the truth lies in between. The symmetry argument assumes equal, equally loaded neighbouring bays.
- **Resolve:**
  1. **Bound it:** report fixed (upper bound) and free (lower bound).
  2. **Model it:** a rotational spring sized from the skin bending stiffness, k ≈ c·D/s with D = E·t³/(12(1−ν²)). Plot λ₁ against k and show where the realistic stiffness falls.
  3. **Best:** model the rib with strips of skin (half a bay each side) riveted on, so the restraint emerges from the model instead of being assumed.

### Problem 2: cantilever vs strut-braced wing
- **What:** we assume a cantilever wing, which gives a large inboard bending moment (36 kN·m at ultimate at η = 0.3).
- **Why it's a problem:** many 4-seat light aircraft (high-wing types) are strut-braced, with much lower inboard moments. Since crushing ∝ M², the crushing load could drop several times.
- **Resolve:**
  1. Make it an explicit scope choice: a cantilever low-wing class (e.g. a PA-28-type configuration).
  2. Argue it is conservative: the highest crushing load, so a rib that passes also passes for a strut-braced wing.
  3. Run one sensitivity case with the moment reduced to represent strut bracing.

### Problem 3: skin (cover) stress of 250 MPa at ultimate
- **What:** to estimate wing-box curvature we sized the covers to carry 250 MPa at ultimate load. Crushing ∝ σ_skin.
- **Why it's a problem:** the compressed upper skin of a light aircraft is usually limited by its own buckling, often at lower stress. 250 MPa is probably conservative but not derived.
- **Resolve:**
  1. Derive it: size the upper skin and stringers for compression buckling or crippling (Bruhn/Niu).
  2. Or bound it: run 150, 200, 250 and 300 MPa and show whether the design conclusions hold.
  3. State the intent: chosen at the upper end of typical values, so the crushing load is conservative.

### The overall fix: a sensitivity table, then an early check with the professor
| Assumption | Baseline | Sensitivity runs | Shows |
|---|---|---|---|
| Flange rotation restraint | fixed | free + 4 spring stiffnesses | bounds and realistic value |
| Wing type | cantilever | moment reduced (strut proxy) | how much conservatism |
| Skin stress | 250 MPa | 150 / 200 / 300 | dependence of λ₁ |
| Rib station | η = 0.3 | 0 / 0.5 | root vs outboard |

That's about 12 runs at about 35 s each. Then take a short brief to the professor (derived loads, verification, mode shapes, this table) and ask which baseline assumptions they accept. **Generate the large dataset only after that.**

---

## 3. Using published papers as proof of concept

**Citations show the method is accepted practice. They don't make our numbers right.** For a real proof of concept, **reproduce a published result** with our pipeline.

### Sources for each problem
**Flange restraint / skin–rib connection**
- Skin–rib flange connection study: critical buckling loads are very sensitive to the connection model; a rib was replaced by simple supports along the skin–flange line ([core.ac.uk PDF](https://files01.core.ac.uk/download/pdf/151644926.pdf)).
- "Appropriate Boundary Condition for FE Analysis of Structural Member Isolated from Global Model" ([ResearchGate](https://www.researchgate.net/publication/352972885_APPROPRIATE_BOUNDARY_CONDITION_FOR_FINITE_ELEMENT_ANALYSIS_OF_STRUCTURAL_MEMBER_ISOLATED_FROM_GLOBAL_MODEL)).
- Elastic-boundary sub-model optimisation, *Aerospace* 2025: supports springs instead of rigid constraints ([doi](https://doi.org/10.3390/aerospace12121062)).
- Box-wing study with skin, ribs and spar webs in SHELL181, ribs connected directly to skin ([arXiv 2110.13463](https://arxiv.org/pdf/2110.13463)).

**Crushing load and cantilever wing**
- Polagangu et al. (NAL): inter-spar ribs, Brazier load, lightening holes, linear buckling; crimping around holes greatly improves buckling ([academia.edu](https://www.academia.edu/78822130/Finite_Element_Analysis_of_Inter_Spar_Ribs_of_Composite_Wing_of_Light_Transport_Aircraft_against_Brazier_Load), [core.ac.uk](https://core.ac.uk/download/11874818.pdf)).
- Nonlinear aerostructural optimisation of flexible wings: rib crushing loads come from the Brazier effect and are proportional to rib spacing ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12689710/)).
- Trailing-edge rib checked by linear buckling against Brazier load ([ResearchGate](https://www.researchgate.net/publication/324129218_Buckling_Analysis_of_Carbon_Epoxy_Trailing_Edge_Wing_Rib)).
- Cantilever vs strut-braced and skin stress are settled by textbooks (Niu, Bruhn, Megson) plus our sensitivity runs, not by papers.

**Holes and buckling (validation targets)**
- Kuhn, NACA 1942, "Strength and Stiffness of Shear Webs With and Without Lightening Holes" ([NTRS](https://ntrs.nasa.gov/archive/nasa/casi.ntrs.nasa.gov/19930093371.pdf)) and "…Round Lightening Holes Having 45° Flanges" ([UNT](https://digital.library.unt.edu/ark:/67531/metadc62591/)). Test data; webs buckle along the line joining hole centres.
- NASA-CR-132548, "Shear Buckling of Plates with Holes" ([Abbott Aerospace](https://www.abbottaerospace.com/downloads/nasa-cr-132548-shear-buckling-of-plates-with-holes/)): benchmark to replicate.

### Proof-of-concept plan
1. Replicate NASA-CR-132548 (perforated plate in shear) with our shell setup.
2. Compare our buckling location and hole-size trend with Kuhn's tests.
3. Cite Polagangu as evidence that the problem setup is established practice.
4. Use the BC papers plus the sensitivity table for the restraint, wing type and skin stress.

*Caveat: sources were found through search summaries and must be read in full before citing; conference and student papers carry less weight than NACA, NASA and journal sources.*

---

## 4. Reading list: papers closest to our project

### Tier 1: read first (full workflow, closest scope)
1. **Polagangu et al., "Finite Element Analysis of Inter Spar Ribs of Composite Wing of Light Transport Aircraft against Brazier Load"** ([academia.edu](https://www.academia.edu/78822130/Finite_Element_Analysis_of_Inter_Spar_Ribs_of_Composite_Wing_of_Light_Transport_Aircraft_against_Brazier_Load), [Semantic Scholar](https://www.semanticscholar.org/paper/Finite-Element-Analysis-of-Inter-Spar-Ribs-of-Wing-Polagangu-Krishna/db9d8e36108aa99d6f4f91395342d9daf72810ed)). Almost our project.
   - Note how the Brazier load is computed, the boundary conditions, and how buckling factors are reported.
   - Reported: crimping raised one rib's buckling factor from 0.46 to 2.88 (verify).
   - Composite wing on a light *transport* aircraft.
2. **"Wing Rib Stress Analysis of DLR-F6 Aircraft"**, IOP Conf. Series ([PDF](https://iopscience.iop.org/article/10.1088/1757-899X/455/1/012033/pdf)). Aluminium rib with lightening holes in ANSYS; step-by-step workflow; static only.
3. **"Effect of Cut-Out Shape on the Stresses in Aircraft Wing Ribs"**, CFD Letters ([PDF](https://semarakilmu.com.my/journals/index.php/CFD_Letters/article/download/113/62/304)). Al 2024-T3, circle vs ellipse; check whether they compared at equal mass.

### Tier 2: foundation data (most respected)
4. Kuhn NACA 1942, shear webs with and without lightening holes ([NTRS](https://ntrs.nasa.gov/archive/nasa/casi.ntrs.nasa.gov/19930093371.pdf)).
5. Kuhn NACA 1942, round holes with 45° flanges ([UNT](https://digital.library.unt.edu/ark:/67531/metadc62591/)).
6. NASA-CR-132548, shear buckling of plates with holes ([Abbott Aerospace](https://www.abbottaerospace.com/downloads/nasa-cr-132548-shear-buckling-of-plates-with-holes/)).

### Tier 3: method papers for specific assumptions
- Skin–rib flange connection sensitivity ([core.ac.uk](https://files01.core.ac.uk/download/pdf/151644926.pdf))
- BCs for an isolated member ([ResearchGate](https://www.researchgate.net/publication/352972885_APPROPRIATE_BOUNDARY_CONDITION_FOR_FINITE_ELEMENT_ANALYSIS_OF_STRUCTURAL_MEMBER_ISOLATED_FROM_GLOBAL_MODEL))
- Elastic-boundary sub-model ([doi](https://doi.org/10.3390/aerospace12121062))
- Trailing-edge rib buckling under Brazier load ([ResearchGate](https://www.researchgate.net/publication/324129218_Buckling_Analysis_of_Carbon_Epoxy_Trailing_Edge_Wing_Rib))
- Nonlinear aerostructural optimisation / Brazier ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12689710/))

### Tier 4: state of the art (future-work slide)
- Modular rib topology + sizing with buckling constraints, WCSMO 2015 ([PDF](https://www.aeromech.usyd.edu.au/WCSMO2015/papers/1218_paper.pdf))
- Regional-jet rib topology, COBEM 2007 ([PDF](http://abcm.org.br/app/webroot/anais/cobem/2007/pdf/COBEM2007-0261.pdf))
- NASA rib and spar topology under aeroelastic loads ([NTRS](https://ntrs.nasa.gov/api/citations/20140007307/downloads/20140007307.pdf))
- Topology optimisation under thermo-elastic buckling ([arXiv](https://arxiv.org/pdf/2203.14942))

### Textbooks
- **Megson**, *Aircraft Structures for Engineering Students*: load paths, shear flow, ribs.
- **Niu**, *Airframe Structural Design* / *Airframe Stress Analysis and Sizing*: rib design, lightening holes, crushing.
- **Bruhn**, *Analysis and Design of Flight Vehicle Structures*: buckling coefficients, interaction, crippling.

### Reading template: fill in for each Tier 1 paper
| Step | Paper does | We do |
|---|---|---|
| Geometry and material | | NACA 2412 rib, Al 2024-T3 |
| Load derivation | | Schrenk + thin-airfoil + Brazier |
| Boundary conditions | | spar lines + skin restraint on flanges |
| Element and mesh | | SHELL181, convergence check |
| Analysis | | static + linear buckling |
| Verification / validation | | benchmarks + NACA/NASA comparison |
| Results and design change | | holes vs buckling and mass |

Suggested order: #1 → #4 → #6 → #2 → the BC paper.

---

## 5. What software earlier work used

- **Our v1 project:** real **ANSYS Mechanical APDL 2022 R1** finite-element runs (~280 solver runs, each with `.inp` and `.err`), automated by Python.
  - The "ML surrogate" was only a plan; no ML code or library exists.
  - The documents were probably written with an AI assistant (the PDF author line reads "Structural AI Team"). Several README numbers disagreed with the raw ANSYS output, as is typical of unchecked AI summaries. The engineering numbers themselves come from ANSYS.
- **Polagangu et al. (NAL):** conventional FE in **MSC Nastran / Patran** (Patran to build the model, Nastran to solve, linear buckling), not ANSYS and not AI.
  - Results: crimping around cutouts gave lateral stability against Brazier load; inter-spar rib mass dropped 15.77%.
  - Same method as ours; different software. ANSYS is equally industry-standard. Our added value is automation and a systematic sweep.

---

## 6. Loads, boundary conditions and roadmap (summary)

*Full explanation: [PROJECT_GUIDE.md](PROJECT_GUIDE.md).*

### Loads on a wing rib
| Load | Physics | In our model |
|---|---|---|
| Air pressure | suction and pressure on the skin, collected over the rib spacing and riveted into the cap flanges; the rib acts as a deep beam between spars | ✅ LC1, Schrenk + thin-airfoil ΔCp shape |
| Crushing (Brazier) | wing curvature turns the skin forces inward and squeezes the rib; ∝ M² | ✅ LC2, governs |
| Shear flow / torsion | nose lift and pitching moment twist the box; ribs redistribute shear flows | ❌ limitation (needs a wing-box model) |
| Concentrated | gear, engine, hinges | ❌ not a heavy rib |
| Fuel, inertia, gust, fatigue, thermal | situation-specific | ❌ scope notes |

Limit load (n_lim) must cause no detrimental permanent deformation; ultimate load (1.5 × limit) must cause no failure. Air load ∝ n, crushing ∝ n², so the two levels are solved separately.

### Boundary conditions
- **Fidelity ladder:**
  - (1) rib alone, rigid supports (baseline sweep);
  - (2) rib + springs;
  - (3) rib + skin and spar strips (validation);
  - (4) wing-box segment.
- **Spar joint (end-flange rivet line):** UY = UZ = 0 (the spar web is stiff in its own plane), UX free except one node, rotations pinned (clamped as a sensitivity case).
- **Skin joint (cap rivet line):** UZ = 0 (skin stiff spanwise), ROTX = 0 (skin continuity; bounded), UY free (loads enter), UX free (conservative).
- **Polagangu's exact BCs:** to be confirmed from the full text: rib alone or box segment? joints modelled how? Brazier load applied how?

### Roadmap
| # | Step | Status |
|---|---|---|
| 0 | Literature reading | next |
| 1 | Reference aircraft and rib | done (values to confirm) |
| 2 | Load derivation | done |
| 3 | Parametric FE model | done |
| 4 | Verification | partly done |
| 5 | Sensitivity study | next |
| 6 | Validation proof of concept (NASA-CR-132548, Kuhn) | next |
| 7 | Brief → professor feedback | next |
| 8 | Hand calculations H2–H9 | to do |
| 9 | Dataset | to do |
| 10 | Analysis and Pareto front | to do |
| 11 | Optimisation | to do |
| 12 | ML surrogate (optional) | to do |
| 13 | Higher fidelity (optional) | to do |
| 14 | Report | to do |

---

## 7. Pen-and-paper worksheet: what we must decide

*No values are filled in. Fill each blank from a paper, the regulation, a textbook or a sensitivity run, and record the source next to it.*

### Page 1: The problem in one sentence
> For a thin formed metal inter-spar wing rib, how do lightening holes (count, size, position) and web thickness trade mass against buckling resistance under realistic wing loads, and what is the lightest design that doesn't buckle?

| | |
|---|---|
| Objective | minimise rib mass |
| Constraints | no buckling up to a chosen load level; no yield at limit; no failure at ultimate |
| Design variables | web thickness, number of holes, hole size, hole position (later: lips, shape) |
| Fixed by scope | aircraft class, rib station(s), airfoil, spar positions, material, flange layout |

Buckling is the core: thin ribs buckle long before they yield, and holes save mass but weaken buckling resistance.

### Page 2: Novelty (honest)
Single-rib FE with holes is not new. Defensible contributions:
1. A **systematic map** of the design space under **combined air + crushing** load, not a 1–5 design case study.
2. **Quantified boundary-condition uncertainty**, bracketed.
3. **Verified and validated, reproducible automation.**
4. A **surrogate that transfers across ribs of the wing** (Sections 8–9): physics-informed, nondimensional, validated on unseen ribs.

The level of novelty is methodological and systematic.

### Page 3: Scope parameters
| # | Decide | Options / question | Decide from |
|---|---|---|---|
| S1 | Aircraft class / regulation | CS-23 vs CS-25 | brief, professor |
| S2 | Wing type | cantilever vs strut-braced | reference aircraft (affects crushing) |
| S3 | Aircraft data | MTOW, wing area, span | published aircraft class / textbook |
| S4 | Rib station(s) | one station or a span range | critical loads; transfer study |
| S5 | Airfoil and chord | | reference aircraft |
| S6 | Spar positions | | reference / textbook |
| S7 | Rib spacing | | reference / Niu |
| S8 | Skin thickness | | reference / box sizing |
| S9 | Flange width, bend radius, direction | | sheet-metal practice (Niu) |
| S10 | Material and temper | 2024-T3 / 7075-T6 / other | papers; buckling depends on E |
| S11 | Allowables basis | MMPDS A / B / typical | what can be cited |

### Page 4: Load conditions
- **L1 cases:** manoeuvre / gust / both; air / crushing / shear flow / concentrated; separate + combined. *From:* CS-23 requirements, papers.
- **L2 level:** limit load factor (regulation formula); factor of safety; **which criterion at limit and which at ultimate** (key professor decision).
- **L3 air load:** spanwise method (elliptic / Schrenk / vortex-lattice); chordwise method (thin-airfoil / XFOIL / C_p data); section c_l at the design point; upper/lower split. The inter-spar share follows from the chordwise distribution.
- **L4 crushing:** bending moment at the station (from spanwise lift + wing type); box idealisation (depth, cover area or stress); Niu/Megson formula.
- **L5 application:** rivet line vs bend line; nodal forces following the derived shape.

### Page 5: Boundary conditions
| # | Decide | Options | From |
|---|---|---|---|
| B1 | Modelling level | rigid / springs / skin strips / box | papers, time |
| B2 | Spar translations held | UX, UY, UZ | spar-web stiffness logic |
| B3 | Spar rotations | pinned / clamped / spring | papers + sensitivity |
| B4 | Skin translations held | UZ, UX? | skin in-plane stiffness |
| B5 | Flange rotation | free / fixed / spring | continuity + papers + sensitivity |
| B6 | Rigid-body suppression | minimal set | FE practice |
| B7 | Singularity handling | fillet / exclusion band | FE practice (state it) |
| B8 | BC validation | compare with next fidelity level | |

### Page 6: Geometry and design variables
| # | Decide | From |
|---|---|---|
| G1 | thickness range (**standard sheet gauges**, discrete?) | supplier gauges, Niu |
| G2 | number of holes | practice, rib length |
| G3 | hole size ratio range | Kuhn NACA, Niu |
| G4 | hole positions (equal spacing vs free) | mode shapes show position matters |
| G5 | hole shape | scope |
| G6 | hole lips (height, angle) | Kuhn 45° flanges, Polagangu crimping |
| G7 | manufacturing rules (ligament, edge distances) | Niu / practice |
| G8 | fixed features (flange width, bend radius) | Page 3 |

### Page 7: Mesh (values come from the study, not up front)
| # | Decide |
|---|---|
| M1 | element type: SHELL181 vs SHELL281 (benchmark + convergence) |
| M2 | integration: full vs reduced |
| M3 | global size: **from the convergence study** |
| M4 | hole-edge refinement |
| M5 | flange and corner mesh |
| M6 | convergence quantities: λ₁, peak stress, displacement |
| M7 | convergence criterion and tolerance (GCI) |
| M8 | element quality limits |

### Page 8: Analysis settings
A1 analysis types (linear static + eigenvalue buckling; nonlinear check?) · A2 number of modes · A3 eigenvalue range (positive) · A4 load level for buckling (limit / ultimate) · A5 outputs (mass, λ₁…λₙ, mode type, stresses and where, displacement, reactions) · A6 pass/fail rule (margins).

### Page 9: Verification and validation
- **V-a verification checks:** mass, equilibrium, plate shear buckling, plate with hole, plate compression buckling.
- **V-b acceptance tolerances.**
- **V-c validation reference:** NASA-CR-132548, Kuhn NACA, Polagangu.
- **V-d rib hand calculations:** beam shear flow, shear and compression buckling bounds, interaction, crippling.

### Page 10: Dataset
D1 variables and ranges · D2 load case(s) per sample · D3 sampling (grid / Latin hypercube / Sobol) · D4 size and train/test split · D5 fixed converged mesh · D6 recorded outputs (+ inputs, commit, status) · D7 invalid / failed handling · D8 separate sensitivity dataset · **D9 rib-geometry and load-ratio variables (for transfer, Sections 8–9).**

**The dataset alone answers:** which variable matters most; where the feasibility boundary (λ₁ = 1) lies; the mass vs λ₁ Pareto front; which buckling mode governs where.

### Page 11: ML surrogate
- **ML1 inputs:** nondimensional groups (Section 9).
- **ML2 outputs:** λ₁ (as Λ), max stress, mode type.
- **ML3 model:** Gaussian process / gradient boosting / neural network.
- **ML4 accuracy:** test error, especially near λ₁ = 1.
- **ML5 use:** feasibility maps, optimisation, sensitivity, uncertainty.
- **ML6 confirmation:** check the optimum in ANSYS.
- **ML7 transfer test:** held-out ribs (stations not used in training).

When ML is justified: more variables; many ribs × stations × load cases; uncertainty-aware search. For one rib with four variables, direct FE is enough. Say so.

### Page 12: Why the professor should care
1. Physics: thin ribs are **stability-critical, not strength-critical**; crushing can dominate the air load.
2. FE discipline: derived loads, verification, validation, convergence, bounded boundary conditions.
3. Engineering answer: where holes can go and how big, for how much mass saved.
4. Transferable method: other ribs, frames, spar webs; surrogates for wing-level optimisation.

### Page 13: Order of filling
Pages 1 and 3 → read papers, fill Pages 4–6 with sources → Page 9 → sensitivity + mesh studies → **professor checkpoint** → Page 10 → Page 11 → optimisation → report.

---

## 8. Can the surrogate optimise other ribs?

**As originally scoped, no.** It was trained on one rib (one station, one depth profile, one load), so on any other rib it would extrapolate.

**What differs between ribs:** length between spars and depth (taper); air load magnitude (spanwise lift); crushing (∝ M², falls fast toward the tip); the **crushing/air ratio** (the load shape).

**How to make it general:**
1. Add rib-describing inputs: geometry (length, depths), load ratio, plus the design variables.
2. Use physics scalings so fewer samples are needed (Section 9).
3. Prove transfer: train on some stations and test on an unseen rib (**leave-one-rib-out**).

**What this gives:** optimal holes and thickness for **every rib along the span** in seconds; a real justification for ML; stronger novelty: *"a physics-informed, nondimensional surrogate predicting buckling of lightened ribs across the span, validated on unseen ribs."*

**Cost:** about 1–2k FE runs instead of ~460 (overnight runs). Valid only for the same airfoil family, material, flange type and BC approach, within the trained ranges. **The order doesn't change:** verify and validate the single rib first.

---

## 9. The nondimensional trick, with examples

### The idea
Rewrite the problem in **ratios instead of absolute numbers**, so that many different-looking ribs become the **same problem**. One dataset and one surrogate then cover them all.

### Example 0: you already use it (the plate buckling chart)
**σ_cr = k · π²E / (12(1−ν²)) · (t/b)²**
`k` depends only on the aspect ratio a/b and the edge support, so one chart covers every plate.
**Our surrogate is a "k-chart" for lightened ribs under combined load:** FE generates it and ML stores it.

### Trick 1: load magnitude drops out (exact)
Linear buckling: **λ × P = constant** for the same load shape.
- Our rib at limit: λ₁ = 1.98.
- Same rib, 20% less load: λ = 1.98 / 0.8 = **2.475** (no new FE run).
- At ultimate (1.5 × limit, same shape): λ = 1.98 / 1.5 = **1.32**.
→ Never sample load magnitude; rescale instead.

### Trick 2: keep only the load *shape*, as one ratio
**R = crushing load / air load.** Along the span, air load falls with local lift and crushing falls with M² (faster), so R changes from rib to rib.
| Rib | Air (limit) | Crushing (limit) | R |
|---|---|---|---|
| η = 0.3 (computed) | 567 N | 1476 N per cap | ≈ 2.6 |
| outboard (illustration) | smaller | much smaller | lower, e.g. ≈ 1 |
| near tip (illustration) | small | ≈ 0 | → 0 (air load only) |

Large R: the web is squeezed, giving compression buckling (one big bulge). R ≈ 0: the web is sheared, giving diagonal shear buckling. Same R + same ratios → same λ after Trick 1.

### Trick 3: material drops out (exact, linear elastic)
λ ∝ E.
- 2024-T3 (72.4 GPa): 1.98.
- 7075-T6 (71.7 GPa): 1.98 × 71.7/72.4 ≈ **1.96**.
- A material at half the stiffness: λ halves.

### Trick 4: geometry as ratios
| Ratio | Meaning |
|---|---|
| L/h | bay length ÷ depth |
| d/h | hole diameter ÷ local depth |
| n | number of holes |
| x_hole/L | hole position |
| h_rear/h_front | taper |
| t/h | web thinness |

| | Rib A (inboard) | Rib B (smaller chord, illustration) |
|---|---|---|
| L | 675 mm | 540 mm |
| h | 170 mm | 136 mm |
| **L/h** | **3.97** | **3.97** |
| hole | 85 mm | 68 mm |
| **d/h** | **0.5** | **0.5** |

Rib B is a scaled copy of Rib A, so both fall on the same point of the chart.

### Trick 5: thickness approximately drops out (FE must confirm)
Stress from load ∝ P/(h·t); buckling stress ∝ E(t/h)², so **λ ∝ E·t³/(P·h)**.
- t 0.8 → 1.0 mm gives λ × 1.95, so 1.98 → **≈ 3.9** (rule of thumb only).
- Flanges and holes break exact scaling; the surrogate learns the difference.

### Putting it together
**Dimensionless buckling number: Λ = λ · P · h / (E · t³)**
**Surrogate learns: Λ = f(L/h, d/h, n, x/L, taper, t/h, R)**

For any rib: compute its ratios and R → surrogate gives Λ → **λ = Λ · E · t³ / (P · h)** → check λ ≥ 1 → iterate the holes and thickness to the lightest passing design.

| Approach | Dimensions | Covers |
|---|---|---|
| raw variables (mm, N, MPa) | ≈ 10 | needs thousands of runs; can't extrapolate |
| **nondimensional** | ≈ 7 | hundreds to ~2k runs; every rib in the family |

### Caveats
- Tricks 1 and 3 are exact for linear buckling; 4 and 5 are approximate.
- Trick 2 assumes a similar air-load shape (same airfoil family).
- Valid only inside the trained ranges.
- Always confirm each final optimum with one ANSYS run.

**For the sheet:** surrogate learns Λ = f(L/h, d/h, n, x/L, taper, t/h, R); exact scalings λ ∝ 1/P and λ ∝ E; approximate λ ∝ t³ corrected by the surrogate; proved on unseen stations.

---

## 10. Study plan: concepts to master, with diagram resources

*Study in this order. Each topic lists what to learn, why it matters here, and resources with diagrams (external links; nothing generated).*

### A. Wing structure and load paths
- **Learn:** spar caps and webs, skin and stringers, ribs (plain vs heavy, formed vs machined), the torsion box, the load path skin → rib → spar → root; plain vs flanged lightening holes.
- **Why:** explains every BC and load in the model.
- **Resources (diagrams):** [Pilot Institute: parts of a wing (labelled cutaway)](https://pilotinstitute.com/parts-of-a-wing/) · [Embry-Riddle worked examples: wing anatomy](https://eaglepubs.erau.edu/introductiontoaerospaceflightvehicles/?p=8103) · [LibreTexts: structural elements of the wing](https://eng.libretexts.org/Bookshelves/Aerospace_Engineering/Fundamentals_of_Aerospace_Engineering_(Arnedo)/04%3A_Aircraft_structures/4.04%3A_Structural_components_of_an_aircraft/4.4.02%3A_Structural_elements_and_functions_of_the_wing) · [TU Delft AE1102 structures slides](https://ocw.tudelft.nl/wp-content/uploads/AE1102_Structures_Slides_4.pdf) · [TU Delft: main takeaways on wing structures](https://ocw.tudelft.nl/course-readings/3-4-6-main-takeaways-on-wing-structures/) · [AOPA: wing ribs](https://www.aopa.org/news-and-media/all-news/2021/march/flight-training-magazine/what-am-i-wing-ribs) · [Wikipedia: rib (aeronautics)](https://en.wikipedia.org/wiki/Wing_rib) · [Wikipedia: lightening holes](https://en.wikipedia.org/wiki/Lightening_holes)
- **Textbook:** Megson (wing structures, rib analysis); Niu (rib design).

### B. Flight loads and regulations
- **Learn:** load factor; limit vs ultimate; factor of safety 1.5; V-n diagram (manoeuvre and gust); CS-23 / 14 CFR Part 23 structure requirements.
- **Why:** sets the load level and the pass/fail criteria.
- **Resources:** [Embry-Riddle: flight manoeuvres and gusts (V-n)](https://eaglepubs.erau.edu/introductiontoaerospaceflightvehicles/chapter/maneuvers-gusts/) · [Computational Design Lab: V-n diagram](https://computationaldesignlab.github.io/aircraft-design/trade_study/vn_diagram.html) · [AOPA: operating within the envelope](https://www.aopa.org/news-and-media/all-news/1998/may/flight-training-magazine/operating-within-the-envelope--part-1)
- **Primary:** EASA CS-23 / 14 CFR Part 23 (read the structure sections).

### C. Aerodynamic load distribution
- **Learn:** pressure coefficient and ΔCp; thin-airfoil theory (angle-of-attack and camber loading); spanwise lift (lifting line, elliptic, **Schrenk**); C_L,max.
- **Why:** gives the air load magnitude and shape on the rib.
- **Resources:** [Embry-Riddle: thin airfoil theory](https://eaglepubs.erau.edu/introductiontoaerospaceflightvehicles/chapter/thin-airfoil-theory) · [MIT 16.100: lift generation](https://ocw.mit.edu/courses/16-100-aerodynamics-fall-2005/96f80580fc66734973977820f1411ede_4liftgen.pdf) · [Stanford AA200 Ch. 11: 2D airfoil theory](https://web.stanford.edu/~cantwell/AA200_Course_Material/AA200_Lectures/AA200_Ch_11_Two_Dimensional_Airfoil_Theory_Brian_Cantwell.pdf) · [Schrenk, NACA TM 948 (original)](https://ntrs.nasa.gov/api/citations/19930094469/downloads/19930094469.pdf) · [Wikipedia: lifting-line theory](https://en.wikipedia.org/wiki/Lifting-line_theory)
- **Tool to learn later:** XFOIL (C_p distributions).

### D. Thin-walled structures: bending, shear flow, Brazier
- **Learn:** beam bending (σ = My/I), shear flow q = V·Q/I, open vs closed sections, shear centre, structural idealisation (booms and panels), torsion of boxes, **Brazier crushing** (∝ curvature² ∝ M²).
- **Why:** the rib-as-a-beam hand calculation (H2) and the crushing load (LC2).
- **Resources:** [Wikipedia: shear flow](https://en.wikipedia.org/wiki/Shear_flow) · [Univ. Sydney: shear flow examples](https://www.aeromech.usyd.edu.au/structures/acs1-p26.html) · [MSU worked example (box beam)](https://ae.msstate.edu/tupas/exp/A15.2_ex1.html) · [TU Delft: shear flow in thin-walled section](https://ocw.tudelft.nl/course-lectures/shear-flow-thin-walled-section-2/) · [IIT Madras AS3020 module 4](https://ae.iitm.ac.in/~nidish/courses/as3020/files/f25/as3020_mod4.pdf) · [SlideShare: shear of thin-walled beams](https://www.slideshare.net/scemd3/lec4-shear-of-thin-walled-beams) · [SlideShare: structural idealisation](https://www.slideshare.net/slideshow/structural-idealisation-12019/188574397) · [Wikipedia: Brazier effect](https://en.wikipedia.org/wiki/Brazier_effect)
- **Textbook:** Megson (bending, shear, torsion, idealisation); Niu (rib crushing).

### E. Stability: plate buckling (the core of this project)
- **Learn:** Euler column buckling; plate buckling σ_cr = kπ²E/(12(1−ν²))(t/b)²; **k-charts** for compression and shear against a/b and edge support; combined loading interaction (R_c + R_s² ≤ 1); post-buckling and diagonal tension (Kuhn); flange crippling; effect of holes on buckling.
- **Why:** λ₁ is the design driver; all hand checks H4–H9.
- **Resources:** [LibreTexts: compression buckling of rectangular plates (k-chart)](https://eng.libretexts.org/Under_Construction/Aerospace_Structures_(Johnson)/11%3A_Buckling_of_columns_and_plates/11.01%3A_Compression_buckling_of_thin_rectangular_plates) · [LibreTexts: effect of boundary conditions](https://eng.libretexts.org/Bookshelves/Mechanical_Engineering/Structural_Mechanics_(Wierzbicki)/10%3A_Buckling_of_Plates_and_Sections/10.03%3A_Effect_of_Boundary_Conditions) · [MIT 2.080 lecture 11: plate buckling](https://ocw.mit.edu/courses/2-080j-structural-mechanics-fall-2013/345c462fe40421ea0f795bd35d2e4af1_MIT2_080JF13_Lecture11.pdf) · [NACA TN 1000 (compression k chart)](https://ntrs.nasa.gov/api/citations/19930091813/downloads/19930091813.pdf) · [Kuhn NACA: shear webs with holes](https://ntrs.nasa.gov/archive/nasa/casi.ntrs.nasa.gov/19930093371.pdf) · [NASA-CR-132548: shear buckling of plates with holes](https://www.abbottaerospace.com/downloads/nasa-cr-132548-shear-buckling-of-plates-with-holes/)
- **Textbook:** Bruhn sections C5 (plate buckling), C7 (crippling), C10/C11 (shear webs); Timoshenko & Gere, *Theory of Elastic Stability*; ESDU 71005 (plates in shear).

### F. Stress concentration at holes
- **Learn:** Kirsch solution (K_t = 3 in tension, ≈ 4 for hoop stress in pure shear); finite-width corrections (Heywood/Peterson); von Mises equivalent stress; why holes matter for fatigue.
- **Why:** hole-edge stress checks; v1's Peterson benchmark.
- **Resources:** [Wikiversity: plate with hole in tension](https://en.wikiversity.org/wiki/Introduction_to_Elasticity/Plate_with_hole_in_tension) · [fracturemechanics.org: the hole story](https://www.fracturemechanics.org/hole.html) · [Wikipedia: Kirsch equations](https://en.wikipedia.org/wiki/Kirsch_equations) · [MIT 2.002 lab (stress concentration)](https://www.ocw.mit.edu/courses/2-002-mechanics-and-materials-ii-spring-2004/09e8137971e754b1b7290a33a100bb05_lab_4_s04.pdf)
- **Textbook:** Pilkey & Pilkey, *Peterson's Stress Concentration Factors*.

### G. Finite element method fundamentals
- **Learn:** stiffness matrix K·u = F; shape functions; element types (beam, plane stress, shell, solid) and when to use each; first vs second order elements; integration (full / reduced, hourglassing, shear locking); mesh quality; singularities; linear static procedure; **eigenvalue buckling (K + λK_σ)φ = 0**, with prestress; modes and load multipliers; linear vs nonlinear buckling and imperfections.
- **Why:** every modelling choice must be defended.
- **Resources:** [ANSYS help: eigenvalue buckling analysis](https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/wb_sim/ds_buckling_analysis_type.html) · [ANSYS APDL: buckling process](https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/ans_str/Hlp_G_STR7_5.html) · [ANSYS: types of buckling analyses](https://ansyshelp.ansys.com/public/Views/Secured/corp/v251/en/ans_str/Hlp_G_STR7_2.html) · [ANSYS theory: buckling](https://ansyshelp.ansys.com/public/views/secured/corp/v252/en/ans_thry/thy_anproc5.html) · [SOLIDWORKS: linearized buckling](https://help.solidworks.com/2017/English/SolidWorks/cworks/c_Linearized_Buckling_Analysis.htm)
- **Textbooks:** Cook, Malkus, Plesha & Witt, *Concepts and Applications of FEA*; Logan, *A First Course in the FEM*; ANSYS element reference for SHELL181/SHELL281.

### H. ANSYS APDL practice
- **Learn:** APDL scripting (`/PREP7`, `/SOLU`, `/POST1`, `*DO`, `*GET`, `*VWRITE`), keypoints → lines → areas → mesh, `SECTYPE/SECDATA` for shells, `D`/`F` commands, `PSTRES`, `ANTYPE,BUCKLE`, `BUCOPT`, `MXPAND`, reading `.err` warnings.
- **Why:** you must be able to read and modify `src/rib_v2/apdl_shell.py`.
- **Resources:** ANSYS Mechanical APDL Command Reference and Structural Analysis Guide (installed with ANSYS, or ansyshelp.ansys.com); `src/rib_v2/apdl_shell.py` read line by line.

### I. Verification, validation and mesh convergence
- **Learn:** verification vs validation; benchmark problems; equilibrium checks; Richardson extrapolation; **Grid Convergence Index (Roache)**; asymptotic range; refinement ratio.
- **Why:** proof that the numbers are trustworthy.
- **Resources:** [NASA NPARC: spatial convergence / GCI tutorial](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html) · [Roache GCI paper (copy)](https://eclass.upatras.gr/modules/document/file.php/MECH1137/Y%CE%A0%CE%9F%CE%9B%CE%9F%CE%93%CE%99%CE%A3%CE%A4%CE%99%CE%9A%CE%97_%CE%9C%CE%97%CE%A7_%CE%A1%CE%95%CE%A5%CE%A3%CE%A4/%CE%92%CE%BF%CE%B7%CE%B8%CE%B7%CE%BC%CE%B1%CF%84%CE%B1/Papers_4Verification_Validation/Roache.pdf)
- **Textbook:** Roache, *Verification and Validation in Computational Science and Engineering*; NAFEMS benchmark publications.

### J. Materials and allowables
- **Learn:** Al 2024-T3 vs 7075-T6 (E, Fty, Ftu, fatigue, formability); MMPDS A / B / S basis; why buckling depends on E, not strength.
- **Resources:** MMPDS handbook (library access); Niu, materials chapter.

### K. Dimensional analysis (for the transferable surrogate)
- **Learn:** Buckingham Π theorem; choosing repeating variables; dimensionless groups (as Reynolds number in aerodynamics, k in plate buckling).
- **Why:** Section 9; makes one surrogate cover all ribs.
- **Resources:** [Purdue: Buckingham Π, method of repeating variables](https://engineering.purdue.edu/~wassgren/teaching/ME30800/NotesAndReading/DimensionalAnalysis_BuckinghamPi_MethodOfRepeatingVariables_Reading.pdf) · [Purdue: introduction to dimensional analysis](https://engineering.purdue.edu/~wassgren/teaching/ME30800/NotesAndReading/DimensionalAnalysis_Introduction_Reading.pdf) · [Pressbooks: worked examples in dimensional analysis](https://pressbooks.pub/dimensionalanalysis/?p=30) · [Pressbooks: Buckingham Π method](https://pressbooks.pub/dimensionalanalysis/?p=28)

### L. Design of experiments and surrogate modelling
- **Learn:** full factorial vs Latin hypercube vs Sobol sampling; train/test splits and k-fold cross-validation; regression metrics (RMSE, R², error near a threshold); **Gaussian process regression** (kernels, uncertainty); gradient boosting; extrapolation risk; **Bayesian optimisation** (expected improvement).
- **Why:** dataset design and the ML surrogate.
- **Resources (visual):** [Distill: a visual exploration of Gaussian processes](https://distill.pub/2019/visual-exploration-gaussian-processes/) · [Interactive GP tutorial (Balve)](https://annkristinbalve.github.io/an-interactive-Gaussian-process-tutorial/) · [Visualising Gaussian processes (Hobbs)](https://mark-hobbs.github.io/posts/gp) · [Intuitive tutorial to GP regression (arXiv)](https://arxiv.org/pdf/2009.10862)
- **Textbooks:** Forrester, Sóbester & Keane, *Engineering Design via Surrogate Modelling* (the standard aerospace surrogate text); Rasmussen & Williams, *Gaussian Processes for Machine Learning* (free online).

### M. Optimisation
- **Learn:** objective, constraints and design variables; feasibility; Pareto fronts; gradient-based (SLSQP) vs evolutionary methods; discrete variables (hole count, sheet gauges); confirming optima.
- **Why:** the "lightest rib that doesn't buckle" answer.
- **Resources:** Martins & Ning, *Engineering Design Optimization* (free PDF from the authors); Tier 4 papers in Section 4.

### N. Tools
- **Learn:** Python (numpy, scipy, matplotlib, pandas, scikit-learn); git and GitHub; uv environments; reading the repository code.
- **Why:** to run, change and defend the pipeline yourself.

### Suggested study order (about 3–4 weeks part-time)
A → B → C → D → **E (most time)** → F → G → H → I → J → (K, L, M once the dataset phase starts) → N continuously.

---

## 11. Source list
Every link in this document comes from web search results during the discussion. Several were seen only as search summaries; **read the full source before citing it in a report.** NACA, NASA, ANSYS documentation, textbooks and journal papers carry the most weight; conference, thesis and SlideShare material is secondary.
