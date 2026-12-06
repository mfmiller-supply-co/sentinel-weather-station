"""Direct OpenCascade Hidden Line Removal (HLRBRep_Algo) 2D CAD Vector Projector.

Projects live build123d / OpenCascade B-Rep shapes directly into crisp 2D visible
(and optional hidden) vector polylines using native OCCT 8 HLRBRep_Algo.
"""

from __future__ import annotations

import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepLib import BRepLib
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


def _extract_polylines_from_compound(compound, deflection: float = 0.25) -> list[list[tuple[float, float]]]:
    """Sample all 2D edges from an OpenCascade HLR compound into clean polylines."""
    if compound is None or compound.IsNull():
        return []
    BRepLib.BuildCurves3d_s(compound)
    polylines: list[list[tuple[float, float]]] = []
    exp = TopExp_Explorer(compound, TopAbs_EDGE)
    while exp.More():
        edge = TopoDS.Edge(exp.Current())
        exp.Next()
        try:
            curve = BRepAdaptor_Curve(edge)
            disc = GCPnts_QuasiUniformDeflection(curve, deflection)
            if disc.IsDone() and disc.NbPoints() >= 2:
                pts = []
                for i in range(1, disc.NbPoints() + 1):
                    p = curve.Value(disc.Parameter(i))
                    pts.append((float(p.X()), float(p.Y())))
                polylines.append(pts)
            else:
                u0, u1 = curve.FirstParameter(), curve.LastParameter()
                p0, p1 = curve.Value(u0), curve.Value(u1)
                polylines.append([(float(p0.X()), float(p0.Y())), (float(p1.X()), float(p1.Y()))])
        except Exception:
            continue
    return polylines


def project_shape_hlr(
    shape,
    origin: tuple[float, float, float],
    look_at: tuple[float, float, float] = (0.0, 0.0, 0.0),
    up: tuple[float, float, float] = (0.0, 0.0, 1.0),
    include_hidden: bool = False,
) -> tuple[list[list[tuple[float, float]]], list[list[tuple[float, float]]]]:
    """Run native OpenCascade HLR orthographic projection on a build123d Shape."""
    v_orig = np.array(origin, dtype=float)
    v_look = np.array(look_at, dtype=float)
    v_up = np.array(up, dtype=float)

    z_dir = v_orig - v_look
    z_norm = np.linalg.norm(z_dir)
    z_dir = z_dir / (z_norm if z_norm > 1e-9 else 1.0)

    if abs(np.dot(z_dir, v_up / np.linalg.norm(v_up))) > 0.999:
        v_up = np.array([0.0, 1.0, 0.0])
    x_dir = np.cross(v_up, z_dir)
    x_dir = x_dir / np.linalg.norm(x_dir)

    ax2 = gp_Ax2(
        gp_Pnt(float(v_look[0]), float(v_look[1]), float(v_look[2])),
        gp_Dir(float(z_dir[0]), float(z_dir[1]), float(z_dir[2])),
        gp_Dir(float(x_dir[0]), float(x_dir[1]), float(x_dir[2])),
    )
    proj = HLRAlgo_Projector(ax2)

    hlr = HLRBRep_Algo()
    hlr.Add(shape.wrapped)
    hlr.Projector(proj)
    hlr.Update()
    hlr.Hide()

    hlr_shapes = HLRBRep_HLRToShape(hlr)
    vis: list[list[tuple[float, float]]] = []
    for getter in (hlr_shapes.VCompound, hlr_shapes.OutLineVCompound):
        try:
            vis.extend(_extract_polylines_from_compound(getter()))
        except Exception:
            pass

    hid: list[list[tuple[float, float]]] = []
    if include_hidden:
        for getter in (hlr_shapes.HCompound, hlr_shapes.OutLineHCompound):
            try:
                hid.extend(_extract_polylines_from_compound(getter()))
            except Exception:
                pass

    return vis, hid
