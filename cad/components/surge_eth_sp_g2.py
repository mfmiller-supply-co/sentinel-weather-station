"""Parametric build123d model of the Ubiquiti ETH-SP-G2 Outdoor Ethernet Surge Protector.

Dimensions per Ubiquiti ETH-SP-G2 datasheet:
  91.0 mm (H) x 61.0 mm (W) x 32.5 mm (D), IPX5 UV-stabilized polycarbonate housing.
  Dual shielded RJ45 ports facing DOWN (-Z), M5 grounding screw boss.

Local coordinate convention:
  Origin: Center of rear mounting face (Y = 0), housing extends +Y (+32.5 mm), vertical Z (-45.5..+45.5).
"""

from __future__ import annotations

from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    RectangleRounded,
    extrude,
)


def build_surge_eth_sp_g2() -> Compound:
    """Build the Ubiquiti ETH-SP-G2 outdoor PoE surge protector."""
    with BuildPart() as body_bp:
        with BuildSketch(Plane.XZ):
            RectangleRounded(61.0, 91.0, radius=7.0)
        extrude(amount=-32.5)
        # Bottom recessed cable bay for 2x RJ45 ports facing -Z
        with Locations((0.0, 18.0, -39.0)):
            Box(46.0, 22.0, 16.0, mode=Mode.SUBTRACT)
    body = body_bp.part
    body.label = "eth_sp_g2_housing"

    # Two shielded RJ45 jack shrouds + M5 grounding lug on side/bottom
    with BuildPart() as ports_bp:
        for sx in (-12.0, 12.0):
            with Locations((sx, 16.0, -34.0)):
                Box(14.5, 13.0, 14.0)
        # External M5 brass/stainless grounding screw & serrated lug
        with Locations((30.5 + 3.0, 10.0, -22.0)):
            Cylinder(radius=4.5, height=6.0, rotation=(0, 90, 0))
    ports = ports_bp.part
    ports.label = "eth_sp_g2_ports_and_ground"

    return Compound(label="ubiquiti_eth_sp_g2", children=[body, ports])
