"""Fabricated Part: Sentinel Sensor Interface & Protection Carrier PCB (Rev 1.0).

Dimensions: 54.0 mm (W) x 112.0 mm (L) x 1.60 mm (T), 2-layer FR-4 PCB.
Houses:
  - 2x 1x10 2.54 mm female socket headers (25.40 mm pitch) accepting Olimex ESP32-POE-ISO Rev. O
  - 3x M2 standoff holes aligned with Rev. O MH1/MH2/MH3 for vibration-proof retention
  - 3x 4-pin JST-XH internal shrouded headers (J_WIND, J_RAIN, J_SHIELD) along bottom-left edge
  - Socket/footprint for Adafruit LTC4311 I2C active terminator on left side
  - PTC resettable fuses, TVS ESD arrays, RC reed debounce & ADC filter components

Local coordinate frame:
  Origin: Center of Carrier PCB on back face (Y = 0), component side +Y.
"""

from __future__ import annotations

from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Locations,
    Mode,
    Plane,
    RectangleRounded,
    extrude,
)

from cad.components.esp32_poe_iso import EXT1_X, EXT2_X, MOUNTING_HOLES_LOCAL
from cad.specs import ENCLOSURE, EnclosureLayout


def build_carrier_pcb(cfg: EnclosureLayout = ENCLOSURE) -> Compound:
    """Build the Sentinel Carrier PCB and its mounted headers/connectors."""
    # Offset of ESP32 center relative to Carrier PCB center
    esp_dx = cfg.esp_cx - cfg.carrier_cx  # +12.0 mm (right half of carrier PCB)
    esp_dz = cfg.esp_cz - cfg.carrier_cz  # +5.0 mm

    with BuildPart() as pcb_bp:
        with BuildSketch(Plane.XZ):
            RectangleRounded(cfg.carrier_w, cfg.carrier_l, radius=3.0)
        extrude(amount=-cfg.carrier_t)

        # 4x M3 corner mounting holes (3.2 mm) + 3x M2 support holes for ESP32 Rev. O MH1-MH3
        with BuildSketch(Plane.XZ.offset(0.5)):
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * cfg.carrier_hole_dx, sz * cfg.carrier_hole_dz)):
                        Circle(3.2 / 2.0)
            for mx, mz in MOUNTING_HOLES_LOCAL:
                with Locations((esp_dx + mx, esp_dz + mz)):
                    Circle(2.2 / 2.0)
        extrude(amount=-(cfg.carrier_t + 1.0), mode=Mode.SUBTRACT)
    pcb = pcb_bp.part
    pcb.label = "fab_carrier_pcb_fr4"

    # Mounted electromechanical components on Carrier PCB (+Y side)
    with BuildPart() as comp_bp:
        # Dual 1x10 female 2.54 mm socket headers accepting ESP32 EXT1 & EXT2
        for hx in (EXT1_X, EXT2_X):
            with Locations((esp_dx + hx, cfg.carrier_t + 4.25, esp_dz - 4.5)):
                Box(2.8, 8.5, 25.8)

        # 3x 4-pin JST-XH internal connector headers along left/bottom edge (Wind, Rain, Shield)
        for idx, jz in enumerate((-38.0, -20.0, -2.0)):
            with Locations((-18.5, cfg.carrier_t + 3.5, jz)):
                Box(7.0, 7.0, 12.5)

        # Bulk 100 uF polymer cap + PTC fuse + TVS protection zone (upper-left)
        with Locations((-15.0, cfg.carrier_t + 4.0, 26.0)):
            Box(8.0, 8.0, 10.0)
        with Locations((-15.0, cfg.carrier_t + 1.5, 40.0)):
            Box(12.0, 3.0, 12.0)
    comps = comp_bp.part
    comps.label = "fab_carrier_pcb_headers"

    return Compound(label="fab_sentinel_carrier_pcb", children=[pcb, comps])
