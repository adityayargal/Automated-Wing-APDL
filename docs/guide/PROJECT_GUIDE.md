# Project guide: wing rib loads, boundary conditions, FE concepts and roadmap

> **Update (2026-12-11):** this document describes the day-1 model, which put the load on the flange rivet line. The final model loads the web in its own plane and solves both hinged and clamped edges. See the [README](../../README.md) and [results](../v2/surrogate_results.md).

A self-contained explanation of everything this project relies on. Read it top to bottom once, then use it as a reference.
Notation: N, mm, MPa (N/mm²). "FE" = finite element.

---

## Part A: What a wing rib is and why it exists

A wing is a box beam:
- **Spars** (front and rear) run along the span. Their **caps** (flanges) carry the bending moment; their **webs** carry vertical shear.
- **Skins** (upper and lower), usually stiffened by **stringers**, close the box. They carry bending (as wide flanges), torsion (as shear walls) and the air pressure.
- **Ribs** sit across the box at intervals (here every 350 mm).

A rib has five jobs:
1. **Keep the airfoil shape.** Without ribs the skins would sag or bulge between spars.
2. **Collect the air load from the skin** and pass it to the spars.
3. **Break the skin and stringer panels into short lengths**, so they buckle at a higher stress (buckling stress rises roughly with 1/length²).
4. **Resist the crushing load** that wing bending creates (Part B4).
5. **Introduce concentrated loads**: landing gear, engine mounts, flap and aileron hinges, fuel-tank boundaries.

Because ribs are many and mostly lightly loaded, they're made of thin sheet with **lightening holes** to save weight. Those holes are the design question in this project.

**Our rib:** the part between the front spar (20% chord) and rear spar (65% chord) of a NACA 2412 wing section, chord 1500 mm. It's a **formed sheet-metal rib**: a flat web with its top, bottom and end edges bent 90° into 15 mm **flanges**. The skin is riveted to the top and bottom flanges; the end flanges are riveted to the spar webs.

---

## Part B: Loads a wing rib experiences

### B1. Where loads come from: load factor, limit and ultimate
- **Load factor n** = lift / weight. In a steady pull-up at n = 3.8, the wing lifts 3.8 × the aircraft weight.
- **Limit load** = the largest load expected in service. For a CS-23 / FAR-23 normal-category aeroplane the manoeuvring limit is about **n = 3.8**.
  - At limit load the structure must not suffer detrimental permanent deformation (no yield).
- **Ultimate load** = limit × **factor of safety 1.5** → n = 5.7. The structure must carry it without failure (it may yield, but must not break).
- The **V-n diagram** (flight envelope) shows which speed/load-factor combinations are required. Ribs are usually sized at the high-n corners (manoeuvre) and for gusts.

> In our project: limit n = 3.8, ultimate n = 5.7 (from the regulation). We check stresses at both levels, and buckling at limit (conservative).

### B2. Air (aerodynamic pressure) load: what we model as LC1
- Pressure acts on the skin: suction on the upper surface, over-pressure on the lower. Both push the wing **up** when it lifts.
- The skin spans between ribs and stringers, so the rib collects pressure from a strip half a bay either side: the **tributary width** = rib spacing s = 350 mm.
- **Spanwise distribution:** lift isn't uniform along the span; it's highest inboard and falls to zero at the tip.
  - **Schrenk's method** (accepted by the FAA for light aircraft) averages the planform shape and an ellipse.
  - At our rib station (30% semi-span) local lift is **1.107 ×** the average.
  - The elliptic factor 4/π = 1.273 applies only at the root.
- **Chordwise distribution:** most lift is generated near the leading edge. Thin-airfoil theory gives the pressure-difference shape
  ΔCp(ξ) = c_l,a·(2/π)·√((1−ξ)/ξ) + c_l,c·(8/π)·√(ξ(1−ξ)),  ξ = x/c.
  - First term: lift due to angle of attack, peaked at the leading edge.
  - Second term: lift due to camber, symmetric hump.
  - Integrating between the spars gives **38.5%** of the section lift in the inter-spar segment (55% sits ahead of the front spar).
- **Upper/lower split:** about 70% of the lift comes from upper-surface suction and 30% from lower-surface pressure. This is an assumption with a sensitivity check.
- **Number used:** inter-spar air load ≈ 567 N at limit / 850 N at ultimate, applied along the cap rivet lines with the ΔCp shape.

**How it reaches the rib:** skin → rivets → cap flange. The rib then acts like a short, deep beam between the two spars:
- the web carries **shear** (shear flow q = V/h);
- the flanges carry **bending** (cap force = M/h);
- the spar webs take the reactions.

### B3. Shear-flow and torsion loads (not modelled; a stated limitation)
- Lift ahead of the front spar (the nose part) and the aerodynamic pitching moment twist the wing box.
- The box carries torsion as **shear flow** around its closed skin/spar perimeter.
- At each rib, the rib redistributes concentrated and nose loads into these shear flows, so in reality the rib's edges are also loaded by **tangential shear** from the skin and spar webs (Megson, rib analysis chapter).
- We model the inter-spar rib with only its own tributary air load plus crushing, held at the spars. Including skin shear flows needs a wing-box model; that's future work.

### B4. Crushing load (Brazier effect): what we model as LC2 (the dominant load)
**Physics:**
- When the wing bends upward, the upper skin is in compression and the lower skin in tension, and the box takes on curvature κ = M/(EI).
- Because the skins follow a curved path, their axial forces gain a component pointing **toward the neutral axis**, just as a curved tensioned string pushes on its supports.
- Both skins are therefore pressed **inward**, squeezing the ribs between them.
- Per unit chord, at one cover: w = σ_cover · t_cover · s · κ.
- Total per cap over the inter-spar length: **W_c = 2·σ·M·s/(E·h²)** (box sized so the covers carry stress σ at ultimate).

**Numbers:** cantilever wing, M(η = 0.3) = 36 kN·m at ultimate, σ = 250 MPa, h = 162 mm → **3.32 kN per cap ultimate**.
- Crushing depends on M², so **limit = ultimate / 1.5² = 1.48 kN**.
- That's **≈ 3.9 × the air load**, so crushing governs rib buckling here.
- This agrees with published practice: inter-spar rib studies check ribs against Brazier load by linear buckling (Polagangu et al., NAL).

**Sensitive to:** wing type (cantilever vs strut-braced), cover stress σ, rib station η, rib spacing s. All go into the sensitivity study.

### B5. Concentrated (point) loads: not in our rib, but know them
- Landing gear, engine and pylon, flap and aileron hinges, fuel-tank end ribs, jacking and tie-down points.
- Ribs carrying these are **heavy ribs**: thicker, machined, often with no lightening holes.
- Our rib is a **light (plain) rib**, so none apply. Say this explicitly in the report (scope).

### B6. Other loads (scope notes)
| Load | Where it matters | Our project |
|---|---|---|
| Fuel pressure (static head + sloshing + inertia) | Tank boundary ribs | Not a tank rib: excluded |
| Inertia (rib's own weight × n) | Small for light ribs | Neglected (≪ 1% of applied load) |
| Panel-stabilising loads (ribs keep stringers and skins from buckling) | All ribs; checked as "rib stiffness requirement" | Mentioned, not modelled |
| Thermal | Composite/metal mixes, supersonic | Excluded |
| Repeated (fatigue) loads | Hole edges (K_t ≈ 3) | Out of scope; stated limitation |
| Gust loads | Can exceed manoeuvre loads for light aircraft | Not checked; n = 3.8 manoeuvre used |

### B7. Load cases in the model
| Case | Content | Why |
|---|---|---|
| LC1 | Air load only | Isolate shear-dominated behaviour; check against shear-buckling hand calcs |
| LC2 | Crushing only | Isolate compression across the depth; check against compression-buckling hand calcs |
| **LC3** | **LC1 + LC2 (design case)** | **The real loading** |
| each at **limit** and **ultimate** | Air ∝ n, crushing ∝ n² | They don't scale together, so each level is a separate solve |

---

## Part C: Boundary conditions (BCs): what the paper does and what we should do

### C1. Why BCs are the hardest part
We cut one rib out of a whole wing. Every connection to the removed parts (skin, spars) has to be replaced by a **boundary condition**: a fixed displacement or rotation, a spring, or a force. Buckling loads are **very sensitive** to these choices (shown in the skin–rib-flange study listed in the references). A BC that is too stiff makes the rib look stronger than it is; too soft makes it look weaker.

**Shell node degrees of freedom (DOF):** 3 translations UX, UY, UZ and 3 rotations ROTX, ROTY, ROTZ.
**Our axes:** X = chordwise (front spar → rear spar), Y = vertical, Z = spanwise (normal to the web).

### C2. What the Polagangu (NAL) paper does
I haven't read the full text yet, so I can't state their exact BCs. Read the full PDF ([core.ac.uk](https://core.ac.uk/download/11874818.pdf)) and record:
1. Is the rib modelled alone or inside a wing-box segment with skins and spars?
2. How are the rib–spar and rib–skin joints represented: shared nodes, fixed DOFs, beam or rivet elements?
3. How is the Brazier load applied: nodal forces on the flanges, or by bending the box?

Common practice in comparable studies:
- **Local wing-box segment:** rib edges connected to the top skin, bottom skin, front spar and rear spar, with BCs applied to the box (highest fidelity).
- **Rib alone:** simple supports along the skin–flange nodal line, and the rib–spar line held vertically.

### C3. What should ideally be used (fidelity ladder)
| Level | Model | Pros / cons |
|---|---|---|
| 1 | Rib alone, rigid supports at the spar lines and skin lines (**our current baseline**) | Fast, transparent, ideal for parameter sweeps; BC stiffness assumed |
| 2 | Rib alone with **elastic springs** representing skin and spar stiffness | Same speed; BC stiffness derived from skin/spar properties |
| 3 | **Rib + skin strips (half a bay each side) + spar web strips**, with rigid or periodic BCs on the strip ends | BCs emerge from real parts; the best validation of levels 1–2 |
| 4 | Full wing-box segment (2–3 bays) bent by an applied moment | Brazier load arises naturally; the reference solution, slow |

Plan: run the sweep at **level 1** (with level 2 sensitivity), and validate a few designs at **level 3** (or 4). That's the professional approach: a cheap model for exploration, checked against a richer one.

### C4. Our BCs, joint by joint, with the physical reason

**Spar attachment (end flanges riveted to the spar webs), on the end-flange rivet line:**
| DOF | Value | Why |
|---|---|---|
| UY | 0 | The spar web is very stiff vertically (in its own plane); it carries the rib's vertical reaction |
| UZ | 0 | The spar web is also stiff spanwise (in its own plane) |
| UX | free (except one node) | The spar web is thin and bends easily chordwise; one node fixed only to stop rigid-body sliding |
| Rotations | free (**pinned**); fixed = **clamped** sensitivity | A real rivet line gives partial rotation restraint; pinned and clamped bracket it |

**Skin attachment (cap flanges riveted to the skin), on the cap rivet line:**
| DOF | Value | Why |
|---|---|---|
| UZ | 0 | The skin is very stiff in its own plane (spanwise), so it holds the flange in place spanwise |
| ROTX | 0 (baseline) | The skin continues over the rib into equal neighbouring bays, so by symmetry its spanwise slope at the rib is zero and the flange can't rotate about the chord axis. Without this the one-sided C-rib twists (λ₁ 0.86 vs 1.98). |
| UY | free (load applied here) | The air and crushing loads enter here, so it must not be fixed |
| UX | free | Conservative: ignores the skin acting as an extra rib flange |

**Why not fix everything (fully clamped)?** It would hide real flexibility and over-predict buckling strength. **Why not use simple supports everywhere?** It would ignore the skin's real restraint and under-predict. Each choice above follows the stiffness of the connected part, and the two uncertain ones (spar rotation, flange rotation) are **bracketed by sensitivity runs**.

### C5. Things to watch with BCs
- **Rigid-body motion:** the model must be held in all 6 rigid modes, or the solver fails. Ours: UY + UZ on two vertical lines plus UX at one node.
- **Singularities:** a sharp re-entrant corner next to a fixed edge has stress that grows without limit as the mesh is refined. Don't use peak stress at such points: exclude a small, documented band, or round the corner. (This was the old project's 30 mm-window mistake, done far too broadly.)
- **Loads on fixed DOFs are lost:** a force on a constrained DOF goes straight into the reaction. We put the end-node share of the cap loads on interior nodes.
- **Check equilibrium every run:** Σ reactions = Σ applied loads (our check V6).

---

## Part D: FE and structural concepts used

### D1. Element choice: why shells
- The rib is thin (t = 0.6–1.2 mm vs 120–180 mm depth): thickness/size ≈ 1/150. Shell elements model mid-surface behaviour with membrane (in-plane) and bending (out-of-plane) stiffness.
  - **3D solid elements** would need several elements through 0.8 mm: huge models, and poor bending behaviour if too few.
  - **2D plane-stress elements** (the old project) have no out-of-plane DOF, so they **cannot buckle**. That's why v1 couldn't capture the governing failure.
- **SHELL181:** 4-node, first-order, 6 DOF per node; suited to thin and moderately thick shells, linear and nonlinear. We use **full integration (KEYOPT(3)=2)** for accurate stress and buckling.
- **SHELL281:** 8-node quadratic, better on curved edges (holes) with fewer elements. Planned as a cross-check (needs consistent edge-load lumping).

### D2. Meshing
- Global element size 3 mm; holes divided into 64 elements around the circumference; mapped quads on the flanges; free quads on the web.
- **Mesh convergence:** refine and check that the quantities you use (λ₁, σ_vm) stop changing.
  - The **Grid Convergence Index (GCI, Roache)** turns 3 refinement levels into an error band.
  - λ₁ is already converged (0.05% change, 3 → 2 mm); local peak stress converges more slowly.

### D3. Linear static analysis
Solves K·u = F for displacements u; stresses follow from strains. "Linear" means small deflections and elastic material, so results scale exactly with load. Outputs:
- **Displacements** (stiffness check).
- **Von Mises stress σ_vm** = √(σ₁² − σ₁σ₂ + σ₂² + 3τ²) (plane stress). It's compared with yield (Fty) at limit and ultimate strength (Ftu) at ultimate.
- **Shear stress τ_xy** in the web: the rib's beam-like shear.
- **Reactions:** equilibrium check.

### D4. Eigenvalue (linear) buckling analysis: the core analysis
- Thin plates under compression or shear can suddenly bend out of plane (**buckle**) at stresses far below yield.
- The static solve (with prestress, `PSTRES,ON`) gives the stress state under the applied load. That stress makes a **geometric (stress) stiffness matrix K_σ**, negative in compression.
- Buckling is when total stiffness becomes singular: **(K + λ·K_σ)·φ = 0**.
  - **λ (load multiplier / buckling factor):** buckling happens at λ × applied load.
  - **φ (mode shape):** how the rib buckles (the plots in `figures/v2_day1`).
- How to read λ₁:
  - λ₁ > 1: no buckling at that load.
  - λ₁ < 1: buckles before that load.
  - **Margin of safety MS = λ₁ − 1.**
- Our criterion: **λ₁ ≥ 1 at limit load** (no buckling in normal service; conservative).
- **Limits of linear buckling:** it assumes a perfect, flat plate and ignores imperfections, plasticity and **post-buckling strength** (thin webs can carry more load after buckling, as "diagonal tension", per Kuhn/NACA). Real collapse can be lower (imperfections) or higher (post-buckling). Industry uses linear buckling for sizing with knock-downs; nonlinear analysis is future work.

### D5. Hand calculations (why every FE number needs one)
| Hand calc | Formula / source | Checks |
|---|---|---|
| Plate shear buckling | τ_cr = k_s·π²E/(12(1−ν²))·(t/b)², k_s = 5.35 + 4(b/a)² (simply supported), 8.98 + 5.6(b/a)² (clamped) | λ₁ under LC1, and the benchmark V2 (+0.96%) |
| Plate compression buckling | σ_cr = k_c·π²E/(12(1−ν²))·(t/b)² | λ₁ under LC2 |
| Combined shear + compression interaction | R_c + R_s² ≤ 1 (Bruhn C5) | λ₁ under LC3 |
| Rib as a beam between spars | V(x), M(x); shear flow q = V/h; cap force P = M/h | Web τ, flange stress |
| Stress concentration at a hole | ≈ 3 (tension), ≈ 4 (pure shear), Peterson | Hole-edge stress |
| Flange crippling | Gerard / Needham (Bruhn C7) | Cap flange local failure |
| Webs with lightening holes | Kuhn NACA 1942 charts | Trend of λ with hole size |

**Verification vs validation:**
- **Verification:** "are we solving the equations right?" Benchmarks against closed form (V1–V6).
- **Validation:** "are we solving the right equations?" Comparison with experiments or published independent results (NASA-CR-132548 perforated plates, Kuhn's NACA web tests, the Polagangu rib study). You need both.

### D6. Materials and allowables
- Al 2024-T3 sheet: E = 72.4 GPa, ν = 0.33, ρ = 2780 kg/m³.
- Typical Fty ≈ 345 MPa, Ftu ≈ 483 MPa; design should use **MMPDS B-basis** values (90% of material exceeds them with 95% confidence).
- 2024-T3 rather than 7075-T6 because buckling depends on E (nearly equal) and 2024 has better fatigue and formability.

---

## Part E: Project roadmap, step by step

Each step lists **what**, **why**, **output**, and **the concept you must be able to explain**.

| # | Step | Why | Output | Concept to master |
|---|---|---|---|---|
| 0 | Literature reading (Polagangu, Kuhn ×2, NASA-CR-132548, BC paper, Megson/Niu/Bruhn chapters) | Know accepted practice, find validation data | `docs/references.md` with verified citations | Rib loads, Brazier, shear webs with holes |
| 1 | Define the reference aircraft and rib *(done)* | Every number must trace back to a source | `reference.py`, plan §1 | CS-23 load factors, limit vs ultimate |
| 2 | Derive loads *(done)* | Loads come from physics, not calibration | `docs/load_derivation.md` | Schrenk, thin-airfoil ΔCp, Brazier formula, M² scaling |
| 3 | Build the parametric FE model *(done)* | Automation enables sweeps | `apdl_shell.py`, `run.py` | Shell elements, flanges, holes, mesh controls |
| 4 | Verification (V1, V2, V6 done; V3, V4, V5, V7 next) | Prove the solver setup is right | `docs/verification_*.md` | Benchmarks, equilibrium, GCI |
| 5 | **Sensitivity study** (BCs, cover stress, η, wing type, Gemini numbers) | Find which assumptions control λ₁ | One table plus tornado chart | Bounding uncertain inputs |
| 6 | **Validation proof of concept**: replicate NASA-CR-132548 (and compare trends with Kuhn) | Show the method matches published data | Comparison plot | Validation vs verification |
| 7 | **Partial-outcome brief → professor feedback** | Lock in accepted assumptions before expensive runs | 3–5 page brief | Defending modelling choices |
| 8 | Hand-calc comparisons H2–H9 | Every FE trend has an analytical anchor | Verification doc | Plate buckling, interaction, crippling |
| 9 | Dataset generation: Latin hypercube over t_w, n holes, d/h, position | Map how design changes performance | `data/` CSVs, about 460 runs | Design of experiments |
| 10 | Results analysis: mass vs λ₁, Pareto fronts, mode-type maps | The engineering answer | Plots and findings | Trade-offs, feasibility boundary |
| 11 | Optimisation: minimum mass subject to λ₁ ≥ 1 and stress margins | The "best rib" | Optimum design + FE confirmation | Constrained optimisation |
| 12 | (Optional) ML surrogate + Bayesian optimisation | Faster search over more variables (lips, ellipses) | Surrogate accuracy, new optimum confirmed by FE | Gaussian processes, cross-validation |
| 13 | (Optional) Higher fidelity: rib + skin strips, lipped holes, nonlinear buckling | Strengthen validity | Comparison with level-1 results | Imperfections, post-buckling |
| 14 | Final report and presentation | Communicate and defend | Report, slides, Q&A prep | Everything above |

### What the final project will claim
> "For a CS-23 light-aircraft inter-spar rib under derived air and crushing loads, we quantified how lightening-hole number, size and position trade mass against buckling resistance. We used a verified, automated ANSYS shell model with bounded boundary conditions, validated against published perforated-plate data, and identified minimum-mass designs that meet the limit-load buckling criterion."

---

## Part F: Glossary
| Term | Meaning |
|---|---|
| Spar / cap / web | Main spanwise beam / its flanges (bending) / its plate (shear) |
| Rib | Chordwise member keeping the shape and transferring loads to the spars |
| Inter-spar rib | The part of a rib between the front and rear spars |
| Formed rib | Rib pressed from sheet with bent flanges (as opposed to machined) |
| Lightening hole | Hole cut to save mass |
| Lipped / flanged / crimped hole | Hole whose edge is bent out of plane to stiffen it |
| Tributary width | Strip of skin whose load goes into one rib (= rib spacing) |
| Load factor n | Lift / weight |
| Limit / ultimate load | Max expected load / limit × 1.5 |
| Schrenk distribution | Approximate spanwise lift distribution |
| ΔCp | Pressure-difference coefficient across the airfoil |
| Brazier / crushing load | Inward load on ribs from skin forces following wing curvature |
| Shear flow q | Shear force per unit length in a thin wall (N/mm) |
| Boundary condition | Prescribed displacement/rotation (or spring) replacing removed structure |
| Pinned / clamped | Rotation free / rotation fixed |
| Singularity | Point where FE stress grows without limit as the mesh is refined (sharp corner + constraint) |
| Shell element | 2D element in 3D space with membrane and bending stiffness |
| Eigenvalue buckling | Linear analysis giving load multipliers λ and mode shapes |
| λ₁ / MS | First buckling factor / margin of safety = λ₁ − 1 |
| Von Mises stress | Equivalent stress for ductile yielding |
| K_t | Stress concentration factor = peak stress / nominal stress |
| GCI | Grid Convergence Index: mesh-error estimate from 3 meshes |
| Verification / validation | Solving equations right / solving the right equations |
| Latin hypercube | Space-filling sampling of design variables |
| Pareto front | Set of designs where neither mass nor strength can improve without worsening the other |
| Surrogate model | Fast ML approximation of the FE model |
| MMPDS B-basis | Statistical material allowable used for design |
