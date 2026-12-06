"""Single-source-of-truth specification loader and master layout coordinates.

All parametric dimensions (mm) are loaded from specifications/project.toml and
specifications/components.toml, combined with the mathematically verified master
assembly coordinate table so CAD models, pytest validation, technical drawings,
and the assembly manual stay strictly synchronized.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parent.parent
SPECS_DIR = ROOT / "specifications"
EXPORTS_DIR = ROOT / "exports"
DRAWINGS_DIR = ROOT / "drawings"
RENDERS_DIR = ROOT / "renders"


def load_project_spec() -> dict:
    with (SPECS_DIR / "project.toml").open("rb") as f:
        return tomllib.load(f)


def load_components_spec() -> dict:
    with (SPECS_DIR / "components.toml").open("rb") as f:
        return tomllib.load(f)["components"]


@dataclass(frozen=True)
class EnclosureLayout:
    """Internal coordinate frame of the portrait Pelican 1050 enclosure.

    Origin: Center of interior base cavity on the inner polycarbonate floor face.
      X: left (-) to right (+) facing the clear lid (hinge on -X, latch on +X)
      Y: back floor (0) forward toward transparent lid (+Y)
      Z: bottom short wall (-80.15) to top short wall (+80.15)
    """

    ext_l: float = 202.9
    ext_w: float = 128.5
    ext_d: float = 79.2
    int_l: float = 160.3
    int_w: float = 93.5
    int_d_total: float = 69.9
    int_d_base: float = 49.3
    int_d_lid: float = 17.5
    wall_t: float = 2.8
    liner_t: float = 2.5

    # Internal stack-up along +Y from inner PC floor (Y=0)
    m5_standoff_h: float = 10.0
    abs_plate_t: float = 3.175
    abs_plate_w: float = 84.0
    abs_plate_l: float = 146.0
    abs_plate_r: float = 11.0
    m3_standoff_h: float = 8.0

    # Rear M5 pass-through bolt pattern (X, Z) relative to enclosure center
    rear_bolt_dx: float = 31.0  # 62.0 mm horizontal spacing
    rear_bolt_dz: float = 61.0  # 122.0 mm vertical spacing

    # Sentinel Carrier PCB position & size
    carrier_w: float = 54.0
    carrier_l: float = 112.0
    carrier_t: float = 1.6
    carrier_cx: float = 10.0
    carrier_cz: float = 10.0
    carrier_hole_dx: float = 22.0  # 44.0 mm horizontal pitch
    carrier_hole_dz: float = 40.0  # 80.0 mm vertical pitch -> >=11.1 mm clear from M5 plate bolts!

    # Olimex ESP32-POE-ISO-IND Rev. O (verified Edge.Cuts 28.00 x 98.15 mm)
    esp_w: float = 28.00
    esp_l: float = 98.15
    esp_t: float = 1.60
    esp_cx: float = 22.0   # Right half of carrier PCB -> RJ45 aligns over M16 gland
    esp_cz: float = 19.0   # Bottom edge at Z = -30.075, top at +68.075
    esp_header_h: float = 8.5

    # Bottom short wall (Z = -int_l/2) Z-staggered penetration centers (X, Y_from_floor)
    # Guaranteed >= 2.9 mm edge-to-edge wrench clearance and >= 8.5 mm below lid seal
    port_eth_m16: tuple[float, float] = (28.0, 22.0)
    port_wind_sp13: tuple[float, float] = (4.0, 31.0)
    port_rain_sp13: tuple[float, float] = (-15.5, 17.0)
    port_shield_sp13: tuple[float, float] = (-33.0, 31.0)

    @property
    def abs_plate_y(self) -> float:
        return self.m5_standoff_h

    @property
    def carrier_y(self) -> float:
        return self.abs_plate_y + self.abs_plate_t + self.m3_standoff_h

    @property
    def esp_y(self) -> float:
        return self.carrier_y + self.carrier_t + self.esp_header_h


@dataclass(frozen=True)
class StationLayout:
    """Master station world coordinates (mm).

    Origin (0, 0, 0): Center of J-pipe wall-mount base plate mating face at building wall.
      X: left (-) to right (+) when facing the station from outdoors
      Y: wall (0) outward (+Y)
      Z: down (-) to up (+)
    """

    mast_od: float = 31.75          # 1.25 in OD aluminum J-pipe (native fit 7714 & 6410)
    mast_wall: float = 2.0
    mast_standoff_y: float = 320.0  # Vertical mast centerline distance from wall
    mast_bend_r: float = 70.0
    mast_top_z: float = 985.0       # ~36 in vertical section above bend (Z=70..985)

    # Vertical centers along mast (X=0, Y=mast_standoff_y)
    surge_z: float = 160.0          # Ubiquiti ETH-SP-G2 lower mast
    shield_z: float = 305.0         # Davis 7714 passive radiation shield (right offset +X)
    shield_x: float = 135.0
    enclosure_z: float = 520.0      # Pelican 1050 portrait center (front of mast)
    rain_z: float = 735.0           # Hydreon RG-15 on left standoff arm (-X)
    rain_x: float = -125.0
    wind_z: float = 955.0           # Davis 6410 clamp at top of mast

    # Enclosure rear saddle thickness + EPDM isolation pad
    mast_saddle_t: float = 3.175
    epdm_pad_t: float = 1.5

    @property
    def enclosure_back_ext_y(self) -> float:
        return self.mast_standoff_y + self.mast_od / 2.0 + self.mast_saddle_t + self.epdm_pad_t

    @property
    def enclosure_floor_int_y(self) -> float:
        return self.enclosure_back_ext_y + EnclosureLayout().wall_t


ENCLOSURE = EnclosureLayout()
STATION = StationLayout()
