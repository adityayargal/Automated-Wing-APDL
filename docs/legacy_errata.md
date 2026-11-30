# Errata for the legacy v1 README and PDF report

The original documents in `docs/legacy/` are kept unchanged. These are the corrections, each traced to raw solver output in `legacy/results/`.

| # | Original claim (README / PDF) | Raw evidence | Correction |
|---|---|---|---|
| 1 | Stage D: FE K_t = 3.0635 vs Peterson 3.0560 (0.245%) (README §5 Phase D; PDF §4) | `stage_d/results.txt`: kt_gross 3.025732, kt_peterson_gross 3.085750, discrepancy 1.945% | **FE 3.0257 vs Peterson/Heywood 3.0858, 1.95%** (still passes the 5% gate) |
| 2 | Beam check: δ_bend 0.0977 + δ_shear 0.1118 = 0.2095 mm vs FEA 0.2150 mm at q = 94.51 (README §2B; PDF §2) | `step2_flanges/baseline/results.txt`: 0.215044 mm is at **q = 70**; `stage_e1_flanged/baseline`: 0.290341 mm at q = 94.51 | At q = 94.51: theory 0.0977 + 0.1877 = 0.2854 mm (shear term qL²/(8 G A_web), no shear factor, as in the code) vs FE 0.2903 mm, **1.7%**. The 0.1118 term can't be reproduced. The uncapped check used shear factor 1.2, so the two checks are inconsistent. |
| 3 | Circle mesh study refined 2.0 → 0.25 mm (README Phase C; PDF) | `step2_flanges/conv_d30_lvl1..4` | Levels were **2.0 / 1.0 / 0.5 / 0.35 mm** (final step 0.042%); global size fixed at 2.0 mm |
| 4 | Deflection limit 0.3629 mm protects "wing skin curvature" / "aeroelastic" | `evaluate_feasibility.py` | It is **1.25 × the capped baseline deflection** (0.290334 mm). The factor is arbitrary; no aeroelastic basis. |
| 5 | Mesh verification "on optimal designs" | `mesh_verification/` | The reported best circle (D = 41.99, X = 92.45, 226.5 MPa) was **not** refined. D = 42, X = 100 was refined instead. |
| 6 | 147.2 MPa "intrinsic bending floor" | Baseline nodal export | It is the maximum at the edge of the 30 mm exclusion window (x = 32). The full web reaches 197–224 MPa at x = 4–15 mm. |
| 7 | ML surrogate modelling | Source tree, dependencies | Not implemented (plan only) |
| 8 | `feasibility_report.csv` stiffness column | 31066 = 8000 N / 0.2575 mm | Uses the q = 40 total load with q = 70 results; stale file |
