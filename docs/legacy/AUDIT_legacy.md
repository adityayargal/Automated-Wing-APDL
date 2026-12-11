# Technical audit of legacy v1 (summary)

Audit date: 2026-11-29. Scope: the transferred v1 snapshot (code, ANSYS outputs, datasets, docs).
Labels: **[V]** verified from files or recomputation, **[I]** inference.

## What v1 is
A 200 × 70 mm 2D plane-stress (PLANE183) web:
- 1.5 mm web with 4 × 3 mm cap strips;
- both vertical edges fully clamped;
- uniform top-edge load q = 94.51 N/mm;
- one circular or elliptical hole at y = 35.

It is a deep clamped-clamped I-beam web, not an airfoil-shaped rib. "Flanged" means rib caps on/off, not lipped holes.

## Verified achievements [V]
- 155 dataset solves plus ~120 study runs; 0 errors or warnings in all 279 `.err` files.
- Element-volume mass vs analytic mass within 0.003% for every design.
- Plate-with-hole benchmark within 1.95% of Peterson/Heywood. Capped beam deflection within 1.7% of Timoshenko beam theory at matched load.
- Refined-mesh re-runs differ by 0.10–0.37%.
- Feasible counts as claimed: 38/65 circles, 19/90 ellipses.

## Weaknesses, ranked
1. **Critical: the stress constraint excludes x < 30 mm.** The baseline web reaches 197–224 MPa at x = 4–15 mm [V], where the hogging moment and shear peak. Only the corner node (611 MPa) is a singularity. The "147.2 MPa floor" is the value at the window edge (156/160/183 MPa if the window starts at 25/20/10 mm).
2. **Critical: back-calculated load.** q was chosen so that D = 45 reaches 90% of 230 MPa. With linear elasticity, feasibility is built in by construction and the design ranking doesn't depend on load.
3. **Critical: not a rib model.** No skin, airfoil contour, crushing load or spar flexibility.
4. **Critical: no stability check.** Thin webs with large holes are buckling-critical; plane stress can't capture it.
5. **Critical: documentation errors.** See `legacy_errata.md`.
6. **Major:**
   - No boundary-condition sensitivity study.
   - "Optimisation" is picking the lowest-mass sample (the optimum lies on the D ≤ 42 bound).
   - The circle vs ellipse comparison is unfair (axis-aligned ellipses only, unequal design spaces; the best ellipse W/H = 0.89 performs like a circle).
   - The mesh study refined only the hole edge.
7. **Moderate:**
   - Nodal averaging across the thickness step.
   - Non-standard local K_t.
   - Arbitrary deflection limit.
   - The "reproduction" runs are identical re-runs.
   - Hard-coded WSL paths (fixed by the port).

## Progress estimate
About 60% implemented, about 30% scientifically defensible. Verdict: **continue with re-scoping**, which is the v2 plan.

## Physics findings worth keeping [V]
- Stress rises steeply as the hole moves toward the supports (D = 20: 394 MPa at X = 45 vs 128 MPa at X = 95). Holes belong in low-shear regions.
- Near midspan, the governing location moves from the hole edge to bending of the top chord over the hole at (100, 70).
- Near-circular holes perform best among the axis-aligned shapes tested.
