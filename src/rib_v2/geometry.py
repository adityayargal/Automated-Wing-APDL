"""NACA 4-digit contour of the inter-spar rib and lightening-hole layout.

Rib coordinates: X chordwise from the front spar, Y up (airfoil chord line at Y = 0), Z spanwise.
"""
import math
from dataclasses import dataclass
from typing import List, Tuple

from rib_v2.reference import Rib


def naca_thickness(xc: float, t: float) -> float:
    return 5 * t * (0.2969 * math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc**2 + 0.2843 * xc**3 - 0.1015 * xc**4)


def naca_camber(xc: float, m: float, p: float) -> Tuple[float, float]:
    if xc < p:
        yc = m / p**2 * (2 * p * xc - xc**2)
        dy = 2 * m / p**2 * (p - xc)
    else:
        yc = m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * xc - xc**2)
        dy = 2 * m / (1 - p) ** 2 * (p - xc)
    return yc, dy


def surfaces(xc: float, rib: Rib) -> Tuple[float, float]:
    """Upper and lower surface Y (mm) at chord fraction xc, offset inward by the skin thickness."""
    yt = naca_thickness(xc, rib.naca_t)
    yc, dy = naca_camber(xc, rib.naca_m, rib.naca_p)
    th = math.atan(dy)
    # standard NACA construction (perpendicular to camber line); X shift is < 0.3 mm here and ignored
    yu = yc + yt * math.cos(th)
    yl = yc - yt * math.cos(th)
    return rib.chord * yu - rib.skin_t, rib.chord * yl + rib.skin_t


def rib_edge(x: float, rib: Rib) -> Tuple[float, float]:
    """Top and bottom web edge Y at rib coordinate x (0 = front spar)."""
    return surfaces(rib.x_front + x / rib.chord, rib)


def depth(x: float, rib: Rib) -> float:
    yu, yl = rib_edge(x, rib)
    return yu - yl


@dataclass
class Hole:
    xc: float
    yc: float
    d: float


def hole_layout(rib: Rib, n_holes: int, r_d: float, offset: float = 0.0) -> List[Hole]:
    """n equally spaced holes (bay centres), diameter r_d x local depth, centred on mid-depth.

    offset: shift of the single hole as a fraction of the rib length (n = 1 only).
    """
    L = rib.length
    holes = []
    for i in range(n_holes):
        xc = L * (i + 0.5) / n_holes + (offset * L if n_holes == 1 else 0.0)
        yu, yl = rib_edge(xc, rib)
        holes.append(Hole(xc, 0.5 * (yu + yl), r_d * (yu - yl)))
    return holes


def check_holes(rib: Rib, holes: List[Hole]) -> Tuple[bool, str]:
    """Geometric rules: spar edge distance >= 0.25 h, vertical ligament >= 0.15 h, hole spacing ligament >= 0.5 d."""
    L = rib.length
    for i, h in enumerate(holes):
        hloc = depth(h.xc, rib)
        r = h.d / 2
        if h.xc - r < 0.25 * hloc or L - (h.xc + r) < 0.25 * hloc:
            return False, f"hole {i}: too close to spar"
        for k in range(-10, 11):  # check vertical ligament across the hole width
            x = h.xc + r * k / 10
            yu, yl = rib_edge(x, rib)
            dy = math.sqrt(max(r * r - (x - h.xc) ** 2, 0.0))
            hl = yu - yl
            if (yu - (h.yc + dy)) < 0.15 * hl or ((h.yc - dy) - yl) < 0.15 * hl:
                return False, f"hole {i}: vertical ligament < 0.15 h"
        if i > 0:
            p = holes[i - 1]
            if (h.xc - h.d / 2) - (p.xc + p.d / 2) < 0.5 * max(h.d, p.d):
                return False, f"holes {i-1},{i}: ligament < 0.5 d"
    return True, "ok"


def web_area(rib: Rib, holes: List[Hole], n: int = 2000) -> float:
    L = rib.length
    a = 0.0
    for i in range(n):
        x = (i + 0.5) * L / n
        a += depth(x, rib) * L / n
    return a - sum(math.pi * h.d**2 / 4 for h in holes)


def contour_length(rib: Rib, top: bool, n: int = 2000) -> float:
    L, s = rib.length, 0.0
    prev = rib_edge(0.0, rib)[0 if top else 1]
    for i in range(1, n + 1):
        x = i * L / n
        y = rib_edge(x, rib)[0 if top else 1]
        s += math.hypot(L / n, y - prev)
        prev = y
    return s


def analytic_mass_kg(rib: Rib, holes: List[Hole], t: float, rho: float) -> float:
    """Web + cap flanges + end flanges (sharp corners, no bend allowance)."""
    area = web_area(rib, holes)
    area += rib.flange_w * (contour_length(rib, True) + contour_length(rib, False))
    area += rib.flange_w * (depth(0.0, rib) + depth(rib.length, rib))
    return area * t * rho * 1000.0
