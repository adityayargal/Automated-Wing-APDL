"""Reference aircraft, rib and material definition for v2 (single source of truth).

Every value carries a tag: REG (regulation), LIT (literature), TYP (typical of class,
an assumption), SENS (varied in sensitivity runs), DER (derived here).
Units: N, mm, tonne, MPa unless stated otherwise.
"""
from dataclasses import dataclass, field

G0 = 9.80665  # m/s^2


@dataclass(frozen=True)
class Aircraft:
    mtow_kg: float = 1100.0          # TYP: 4-seat CS-23 normal-category class
    wing_area_m2: float = 16.2       # TYP
    span_m: float = 11.0             # TYP, cantilever wing assumed
    n_limit: float = 3.8             # REG: CS-23 normal category manoeuvre limit
    safety_factor: float = 1.5       # REG: ultimate = 1.5 x limit
    rib_station_eta: float = 0.3     # TYP/SENS: rib station as fraction of semi-span
    cl_section_ult: float = 1.3      # TYP: section lift coefficient at the manoeuvre point (~CLmax)
    alpha_l0_deg: float = -2.1       # LIT: NACA 2412 zero-lift angle (thin-airfoil camber part)

    @property
    def weight_n(self) -> float:
        return self.mtow_kg * G0

    @property
    def wing_loading_pa(self) -> float:
        return self.weight_n / self.wing_area_m2

    @property
    def n_ult(self) -> float:
        return self.n_limit * self.safety_factor


@dataclass(frozen=True)
class Rib:
    chord: float = 1500.0            # TYP, mm
    x_front: float = 0.20            # TYP/SENS, front spar x/c
    x_rear: float = 0.65             # TYP/SENS, rear spar x/c
    rib_spacing: float = 350.0       # TYP/SENS, tributary width, mm
    skin_t: float = 0.8              # TYP, contour offset inward by skin thickness, mm
    flange_w: float = 15.0           # TYP, bent cap / end flange width, mm
    t_web: float = 0.8               # design variable 0.6-1.2 mm
    upper_share: float = 0.70        # TYP/SENS, fraction of air load entering the upper cap
    naca_m: float = 0.02             # NACA 2412
    naca_p: float = 0.4
    naca_t: float = 0.12

    @property
    def length(self) -> float:
        return (self.x_rear - self.x_front) * self.chord


@dataclass(frozen=True)
class Material:
    name: str = "Al 2024-T3 sheet"
    E: float = 72400.0               # LIT (MMPDS typical modulus 10.5 Msi)
    nu: float = 0.33                 # LIT
    rho: float = 2.78e-9             # LIT, tonne/mm^3
    # TYPICAL values (ASM handbook level). Replace with MMPDS B-basis before final reporting.
    Fty_typ: float = 345.0
    Ftu_typ: float = 483.0
    allowables_basis: str = "TYPICAL (placeholder for MMPDS B-basis)"


@dataclass(frozen=True)
class WingBox:
    """Idealised two-cover wing box used only to size the crushing load (LC2)."""
    cover_stress_ult: float = 250.0  # TYP/SENS: cover design stress at ultimate (200-300 MPa)


@dataclass
class Reference:
    aircraft: Aircraft = field(default_factory=Aircraft)
    rib: Rib = field(default_factory=Rib)
    material: Material = field(default_factory=Material)
    box: WingBox = field(default_factory=WingBox)
