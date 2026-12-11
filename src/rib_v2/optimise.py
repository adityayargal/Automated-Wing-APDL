"""Lightest rib at each span station, found with the surrogate and then confirmed in ANSYS.

Design variables: number of holes (0-3), d/h (0.20-0.60), web thickness (standard sheet gauges, or continuous).
Requirements at the chosen load level (surrogate used conservatively, 2 sigma):
    lambda1 >= 1  (no buckling)   and, at limit load, hole-edge von Mises <= Fty (typical value, see reference.py)
    uv run python -m rib_v2.optimise
"""
import json

import numpy as np

from apdl_pipeline.paths import REPO_ROOT
from rib_v2.dataset import BOUNDS, SUPPORTS, run_jobs
from rib_v2.geometry import analytic_mass_kg, check_holes, hole_layout
from rib_v2.reference import Reference
from rib_v2.surrogate import in_range, load_or_train
from rib_v2.wing import STATIONS, WINGS, rib_ref, station

GAUGES = (0.508, 0.635, 0.813, 1.016, 1.270, 1.600, 2.032)      # 0.020 ... 0.080 in sheet, mm
RD = np.round(np.arange(0.20, 0.601, 0.02), 2)
DATA = REPO_ROOT / "data" / "v2_surrogate"


def layouts(ref, chord) -> dict:
    """Valid hole layouts (n, d/h) -> rib mass per mm of thickness (g/mm). Mass is linear in thickness."""
    local = rib_ref(ref, chord)
    out = {}
    for n, rd in [(0, 0.0)] + [(n, float(rd)) for n in (1, 2, 3) for rd in RD]:
        holes = hole_layout(local.rib, n, rd) if n else []
        if check_holes(local.rib, holes)[0]:
            out[n, rd] = analytic_mass_kg(local.rib, holes, 1.0, ref.material.rho) * 1000
    return out


def evaluate(sur, ref, st, support, cands, mass_per_mm):
    E = ref.material.E
    rows = [dict(n=n, rd=rd, t=t, th=t / st.h, phi=st.phi, fwh=ref.rib.flange_w / st.h) for n, rd, t in cands]
    rows = [r for r in rows if in_range(r)]
    if not rows:
        return []
    k = np.array([E * r["t"] ** 3 / (st.P * st.h) for r in rows])
    lam, lam_lo = (sur.predict(rows, support, "Lam", q) * k for q in (0.0, -2.0))
    sig = sur.predict(rows, support, "Sig", 2.0) * np.array([st.P / (st.h * r["t"]) for r in rows])
    out = []
    for r, a, b, s in zip(rows, lam, lam_lo, sig):
        ok = b >= 1 and (st.level != "limit" or s <= ref.material.Fty_typ)
        out.append({**r, "lam": float(a), "lam_lo": float(b), "sig_hole": float(s), "ok": bool(ok),
                    "mass_g": float(mass_per_mm[r["n"], r["rd"]] * r["t"])})
    return out


def lightest(rows):
    ok = [r for r in rows if r["ok"]]
    return min(ok, key=lambda r: r["mass_g"]) if ok else None


def main():
    ref, sur = Reference(), load_or_train()
    results, jobs = [], []
    for w in WINGS:
        for eta in STATIONS:
            lay = layouts(ref, station(ref, w, eta).chord)
            for level in ("limit", "ultimate"):
                st = station(ref, w, eta, level)
                tc = np.linspace(max(BOUNDS["th"][0] * st.h, 0.3), BOUNDS["th"][1] * st.h, 120)
                for s in SUPPORTS:
                    rec = dict(wing=w.name, eta=eta, level=level, support=s, chord=st.chord, h=st.h, air=st.air,
                               crush=st.crush, phi=st.phi)
                    for mode, ts in (("gauge", GAUGES), ("continuous", tc)):
                        solid = lightest(evaluate(sur, ref, st, s, [(0, 0.0, t) for t in ts], lay))
                        holed = lightest(evaluate(sur, ref, st, s, [(n, rd, t) for n, rd in lay if n for t in ts], lay))
                        rec[mode] = dict(solid=solid, holed=holed,
                                         saving_pct=100 * (1 - holed["mass_g"] / solid["mass_g"]) if solid and holed else None)
                    results.append(rec)
                    for kind in ("solid", "holed"):
                        d = rec["gauge"][kind]
                        if d:
                            jobs.append(dict(name=f"{w.name.replace(' ', '_')}_{eta}_{level}_{s}_{kind}", group="verify",
                                             support=s, n=d["n"], th=d["th"], rd=d["rd"], phi=d["phi"], fwh=d["fwh"],
                                             chord=st.chord, P=st.P, E=ref.material.E, esize=3.0, skin_t=ref.rib.skin_t))
    path = DATA / "verify_designs.csv"
    path.unlink(missing_ok=True)                       # designs change when the surrogate changes
    fe = {r["name"]: r for r in run_jobs(jobs, path)}
    err = []
    for rec in results:
        for kind in ("solid", "holed"):
            d = rec["gauge"][kind]
            if d:
                r = fe[f"{rec['wing'].replace(' ', '_')}_{rec['eta']}_{rec['level']}_{rec['support']}_{kind}"]
                d.update(fe_lam=r["lam1"], fe_sig_hole=r["svm_hole"], fe_mass_g=r["mass_kg"] * 1000)
                err.append(100 * (d["lam"] / r["lam1"] - 1))
    (DATA / "designs.json").write_text(json.dumps(results, indent=1) + "\n")
    print(f"ANSYS check of {len(err)} designs: mean |error| {np.mean(np.abs(err)):.2f}%, worst {np.max(np.abs(err)):.2f}%; "
          f"FE lambda1 < 1 in {sum(r['lam1'] < 1 for r in fe.values())}")
    for level in ("limit", "ultimate"):
        print(f"\n{level.upper()}  (gauge thickness)        solid t, mass -> holed t, n x d/h, mass, saving | FE lambda | continuous-t saving")
        for rec in (r for r in results if r["level"] == level):
            a, b = rec["gauge"]["solid"], rec["gauge"]["holed"]
            f = lambda d: f"{d['t']:.2f} mm {d['mass_g']:5.0f} g" if d else "none"
            c = rec["continuous"]["saving_pct"]
            print(f"{rec['wing']:12s} {rec['eta']:.2f} {rec['support']:9s} {f(a)} -> {f(b)}"
                  + (f" {b['n']}x{b['rd']:.2f} {rec['gauge']['saving_pct']:5.1f}% | {b['fe_lam']:.3f} | sig {b['fe_sig_hole']:.0f}" if b else "")
                  + (f" | {c:.1f}%" if c is not None else ""))


if __name__ == "__main__":
    main()
