"""Derived loads for the inter-spar rib (H1, H3 of the plan).

LC1 air load: n * W/S * k_span(Schrenk) * rib spacing * chord, of which the inter-spar
     fraction f_IS follows the thin-airfoil chordwise loading
     dCp(xi) = cl_a (2/pi) sqrt((1-xi)/xi) + cl_c (8/pi) sqrt(xi(1-xi)).
LC2 crushing (Brazier) load from wing-bending curvature of an idealised two-cover box
     sized to the cover stress sigma at ultimate:
         A = M/(h sigma),  kappa = M/(E I) = 2 sigma/(E h),  W_c = sigma A s kappa = 2 sigma M s / (E h^2)
     per cap, uniform along the chord, acting inward (top cap down, bottom cap up).
     Crushing ~ M^2, so limit level = ultimate / SF^2.
"""
import math
from dataclasses import dataclass, asdict

from scipy.integrate import quad

from rib_v2.geometry import depth
from rib_v2.reference import Reference


def schrenk_factor(eta: float) -> float:
    """Local / mean lift per unit span, Schrenk approximation for a rectangular planform."""
    return 0.5 * (1.0 + 4.0 / math.pi * math.sqrt(max(1.0 - eta**2, 0.0)))


def chordwise_split(cl: float, alpha_l0_deg: float):
    cl_c = 2 * math.pi * abs(math.radians(alpha_l0_deg))
    cl_a = cl - cl_c
    return cl_a, cl_c


def dcp(xi: float, cl_a: float, cl_c: float) -> float:
    return cl_a * (2 / math.pi) * math.sqrt((1 - xi) / xi) + cl_c * (8 / math.pi) * math.sqrt(xi * (1 - xi))


def inter_spar_fraction(ref: Reference) -> float:
    a, r = ref.aircraft, ref.rib
    cl_a, cl_c = chordwise_split(a.cl_section_ult, a.alpha_l0_deg)
    part = quad(lambda x: dcp(x, cl_a, cl_c), r.x_front, r.x_rear)[0]
    return part / a.cl_section_ult


def bending_moment_ult_nmm(ref: Reference) -> float:
    """Cantilever wing root-ward moment at the rib station, Schrenk lift, ultimate, no inertia relief."""
    a = ref.aircraft
    s = a.span_m / 2 * 1000.0  # mm
    y0 = a.rib_station_eta * s
    half_lift = a.n_ult * a.weight_n / 2
    norm = quad(lambda y: schrenk_factor(y / s), 0, s)[0]
    lam = lambda y: half_lift * schrenk_factor(y / s) / norm  # N/mm
    return quad(lambda y: lam(y) * (y - y0), y0, s)[0]


def mean_box_depth(ref: Reference, n: int = 200) -> float:
    L = ref.rib.length
    return sum(depth((i + 0.5) * L / n, ref.rib) for i in range(n)) / n


@dataclass
class LoadSet:
    case: str            # LC1 / LC2 / LC3
    level: str           # limit / ultimate
    n: float
    P_rib: float         # N, full-chord section load on this rib at this level
    f_IS: float
    P_air_top: float     # N, upward, upper cap
    P_air_bot: float     # N, upward, lower cap
    W_crush: float       # N per cap, inward
    cl_a: float
    cl_c: float
    k_span: float
    M_station: float     # N mm at this level
    box_depth: float


def load_set(ref: Reference, case: str = "LC3", level: str = "limit",
             f_IS_override: float | None = None, k_span_override: float | None = None) -> LoadSet:
    a, r, m, b = ref.aircraft, ref.rib, ref.material, ref.box
    lvl = 1.0 if level == "ultimate" else 1.0 / a.safety_factor
    n = a.n_ult * lvl
    k = k_span_override if k_span_override is not None else schrenk_factor(a.rib_station_eta)
    P_rib = n * a.wing_loading_pa * 1e-6 * k * r.rib_spacing * r.chord
    f = f_IS_override if f_IS_override is not None else inter_spar_fraction(ref)
    P_is = f * P_rib
    M_ult = bending_moment_ult_nmm(ref)
    h = mean_box_depth(ref)
    W_ult = 2 * b.cover_stress_ult * M_ult * r.rib_spacing / (m.E * h**2)
    W = W_ult * lvl**2
    cl_a, cl_c = chordwise_split(a.cl_section_ult, a.alpha_l0_deg)
    air = case in ("LC1", "LC3")
    crush = case in ("LC2", "LC3")
    return LoadSet(case, level, n, P_rib, f,
                   r.upper_share * P_is if air else 0.0,
                   (1 - r.upper_share) * P_is if air else 0.0,
                   W if crush else 0.0, cl_a, cl_c, k, M_ult * lvl, h)


if __name__ == "__main__":
    ref = Reference()
    for lc in ("LC1", "LC2", "LC3"):
        for lv in ("limit", "ultimate"):
            print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in asdict(load_set(ref, lc, lv)).items()})
