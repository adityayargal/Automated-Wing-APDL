"""Command-line entry points: `uv run rib-...` (names are defined in pyproject.toml)."""
import argparse
import importlib
import runpy
import sys
import time


def _module(name):
    runpy.run_module(name, run_name="__main__", alter_sys=False)


def loads():
    """Air and crushing load on the rib at each span station."""
    _module("rib_v2.wing")


def nasa():
    """NASA CR-132548 plates with holes: our model vs their analysis and tests (ANSYS, ~1 min)."""
    from rib_v2.verify import nasa_cr132548
    nasa_cr132548.main()


def ansys_plots():
    """ANSYS result plots (mesh, stress, deflection, buckling) for the worked example (ANSYS, ~1 min)."""
    from rib_v2 import ansys_plots as m
    m.main()


def plate():
    """Solid plate in shear vs the textbook formula (ANSYS, ~1 min)."""
    from rib_v2.verify import v2_shear_plate
    v2_shear_plate.main()


def mesh():
    """Mesh study, three element sizes (ANSYS, ~2 min; finished cases are reused)."""
    _module("rib_v2.verify.mesh_check")


def handcalc():
    """Solid rib under crushing vs closed-form plate buckling (ANSYS, ~20 s)."""
    _module("rib_v2.verify.hand_crush")


def dataset():
    """640 ANSYS runs, hinged and clamped edges (~20-25 min; finished cases are skipped)."""
    p = argparse.ArgumentParser(prog="rib-dataset", description=dataset.__doc__)
    p.add_argument("--workers", type=int, default=5, help="ANSYS jobs at the same time (default 5, needs ~3 GB free RAM)")
    a = p.parse_args()
    from rib_v2 import dataset as d
    rows = d.run_jobs(d.design(), workers=a.workers)
    print(len(rows), "rows,", sum(r["ok"] for r in rows), "ok")


def surrogate():
    """Train the Gaussian-process surrogate and test it on unseen ribs (no ANSYS, ~2 min)."""
    from rib_v2 import surrogate as s
    s.main()


def validate():
    """Compare models, learning curve, safety margin, stress tests (no ANSYS, ~3 min)."""
    from rib_v2 import validate as v
    v.main()


def optimise():
    """Lightest rib at each span station, confirmed in ANSYS (~5 min)."""
    from rib_v2 import optimise as o
    o.main()


def figures():
    """Redraw the figures from the saved results (no ANSYS)."""
    from rib_v2 import figures_surrogate as f
    f.main()


def predict():
    """Predict the buckling factor of any rib in the family, optionally confirmed by one ANSYS run."""
    p = argparse.ArgumentParser(prog="rib-predict", description=predict.__doc__)
    p.add_argument("--chord", type=float, default=1500, help="wing chord at the rib, mm")
    p.add_argument("--t", type=float, default=1.016, help="web thickness, mm")
    p.add_argument("--holes", type=int, default=2, choices=(0, 1, 2, 3))
    p.add_argument("--dh", type=float, default=0.4, help="hole diameter / local rib depth (0.20-0.60)")
    p.add_argument("--air", type=float, default=567, help="air load between the spars, N")
    p.add_argument("--crush", type=float, default=1476, help="crushing load per cap, N")
    p.add_argument("--ansys", action="store_true", help="also solve this rib in ANSYS")
    a = p.parse_args()
    from rib_v2.dataset import BOUNDS, SUPPORTS, solve
    from rib_v2.geometry import analytic_mass_kg, check_holes, hole_layout
    from rib_v2.loads import mean_box_depth
    from rib_v2.reference import Reference
    from rib_v2.surrogate import in_range, load_or_train
    from rib_v2.wing import rib_ref
    ref = rib_ref(Reference(), a.chord)
    h, P = mean_box_depth(ref), a.air + a.crush
    r = dict(n=a.holes, rd=a.dh if a.holes else 0.0, th=a.t / h, phi=a.crush / P, fwh=ref.rib.flange_w / h)
    holes = hole_layout(ref.rib, a.holes, a.dh) if a.holes else []
    ok, msg = check_holes(ref.rib, holes)
    if not ok:
        sys.exit(f"Invalid hole layout: {msg}")
    print(f"chord {a.chord:.0f} mm, mean depth {h:.1f} mm, t {a.t} mm, {a.holes} holes"
          + (f" of d/h {a.dh}" if holes else "") + f", web+flange mass {analytic_mass_kg(ref.rib, holes, a.t, ref.material.rho) * 1000:.0f} g")
    print(f"ratios: t/h {r['th']:.4f}  crushing share {r['phi']:.2f}  flange/h {r['fwh']:.3f}")
    trusted = in_range(r)
    if not trusted:
        print("WARNING: outside the trained ranges", BOUNDS, "- do not trust this prediction.")
    sur, k = load_or_train(), ref.material.E * a.t**3 / (P * h)
    for s in SUPPORTS:
        t0 = time.perf_counter()
        lam, lo = sur.predict([r], s)[0] * k, sur.predict([r], s, k_sigma=-2)[0] * k
        line = f"{s:8s} buckling factor {lam:6.3f} (2-sigma low {lo:.3f}) -> {('OK' if lo >= 1 else 'NOT SAFE') if trusted else 'no verdict'}  [{1000 * (time.perf_counter() - t0):.1f} ms]"
        if a.ansys:
            q = solve(f"predict_{s}", "predict", s, a.holes, r["th"], r["rd"], r["phi"], r["fwh"], chord=a.chord, P=P,
                      E=ref.material.E, esize=3.0, skin_t=ref.rib.skin_t)
            line += f" | ANSYS {q['lam1']:.3f} ({100 * (lam / q['lam1'] - 1):+.2f}%, {q['wall_s']:.0f} s)" if q["ok"] else f" | ANSYS failed: {q['error']}"
        print(line, flush=True)


def v1():
    """Run one script of the superseded v1 study, e.g. `uv run v1 stage_d`."""
    if len(sys.argv) < 2:
        import pkgutil
        import apdl_pipeline
        names = [m.name for m in pkgutil.iter_modules(apdl_pipeline.__path__) if m.name not in ("config", "paths", "runner")]
        sys.exit("usage: uv run v1 <script>\nscripts: " + ", ".join(names))
    name = sys.argv[1]
    importlib.import_module(f"apdl_pipeline.{name}")
    sys.argv = sys.argv[1:]
    _module(f"apdl_pipeline.{name}")
