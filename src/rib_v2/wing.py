"""Rib loads at any station of a straight-tapered wing (same airfoil and spar positions everywhere).

Lift:     Schrenk (NACA TM 948): mean of the actual chord and the elliptic chord of equal area.
Crushing: N = M^2 z t s / (E I^2) per unit width (METU AE462 project notes; same result as docs/v2/load_derivation.md),
          total per cap W = 2 M^2 s / (E t w h^3) for a two-cover box of width w, depth h, cover thickness t.
          Cover thickness t = max(M / (h sigma w), minimum skin gauge): outboard the minimum gauge governs.
Levels:   air load ~ n, crushing ~ n^2.
"""
import math
from dataclasses import dataclass, replace

from scipy.integrate import quad

from rib_v2.loads import inter_spar_fraction, mean_box_depth
from rib_v2.reference import Reference


@dataclass(frozen=True)
class Wing:
    name: str = "rectangular"
    taper: float = 1.0          # tip chord / root chord


@dataclass(frozen=True)
class Station:
    wing: str
    eta: float
    chord: float                # mm
    h: float                    # mean web depth between spars, mm
    air: float                  # total inter-spar air load, N
    crush: float                # crushing load per cap, N
    level: str
    t_cover: float              # mm
    moment: float               # N mm

    @property
    def P(self) -> float:
        return self.air + self.crush

    @property
    def phi(self) -> float:
        return self.crush / self.P


def chord_at(ref: Reference, wing: Wing, eta: float) -> float:
    a = ref.aircraft
    root = 2 * a.wing_area_m2 / (a.span_m * (1 + wing.taper)) * 1000
    return root * (1 - (1 - wing.taper) * eta)


def schrenk_chord(ref: Reference, wing: Wing, eta: float) -> float:
    a = ref.aircraft
    ell = 4 * a.wing_area_m2 / (math.pi * a.span_m) * 1000 * math.sqrt(max(1 - eta**2, 0.0))
    return 0.5 * (chord_at(ref, wing, eta) + ell)


def rib_ref(ref: Reference, chord: float) -> Reference:
    """Same rib family at another chord (skin thickness is kept; flange width is kept)."""
    return replace(ref, rib=replace(ref.rib, chord=chord))


def station(ref: Reference, wing: Wing, eta: float, level: str = "limit") -> Station:
    a, r, m, b = ref.aircraft, ref.rib, ref.material, ref.box
    semi = a.span_m / 2 * 1000
    n = a.n_limit if level == "limit" else a.n_ult
    lift = lambda e, nn: nn * a.wing_loading_pa * 1e-6 * schrenk_chord(ref, wing, e)      # N/mm of span
    M = lambda nn: quad(lambda e: lift(e, nn) * (e - eta) * semi * semi, eta, 1)[0]
    c = chord_at(ref, wing, eta)
    local = rib_ref(ref, c)
    h, w = mean_box_depth(local), local.rib.length
    t_cov = max(M(a.n_ult) / (h * b.cover_stress_ult * w), r.skin_t)
    crush = 2 * M(n) ** 2 * r.rib_spacing / (m.E * t_cov * w * h**3)
    air = lift(eta, n) * r.rib_spacing * inter_spar_fraction(local)
    return Station(wing.name, eta, c, h, air, crush, level, t_cov, M(n))


WINGS = (Wing("rectangular", 1.0), Wing("tapered 0.6", 0.6))
STATIONS = (0.1, 0.3, 0.5, 0.7, 0.85)

if __name__ == "__main__":
    ref = Reference()
    print(f"{'wing':12s} {'eta':>4s} {'level':>8s} {'chord':>6s} {'h':>6s} {'air N':>7s} {'crush N':>8s} {'phi':>5s} {'t_cov':>6s} {'fw/h':>6s}"
          f" {'t for lam=1: Lam=5 / 13':>24s}")
    for w in WINGS:
        for e in STATIONS:
            for lv in ("limit", "ultimate"):
                s = station(ref, w, e, lv)
                t = [(s.P * s.h / (ref.material.E * L)) ** (1 / 3) for L in (5, 13)]
                print(f"{s.wing:12s} {s.eta:4.2f} {lv:>8s} {s.chord:6.0f} {s.h:6.1f} {s.air:7.0f} {s.crush:8.0f} {s.phi:5.2f} {s.t_cover:6.2f}"
                      f" {15 / s.h:6.3f}   {t[0]:.2f} / {t[1]:.2f} mm  (t/h {t[0] / s.h:.4f} / {t[1] / s.h:.4f})")
