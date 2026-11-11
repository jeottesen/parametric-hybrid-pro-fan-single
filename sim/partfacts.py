"""Geometry facts for one part (bounding box, volume, hole sizes and spacings). Same facts as split_step.py writes, plus: cylinders under 1.5 mm are ignored
(mesh / texture artefacts, they only cluttered the hole lists)."""

import collections
import itertools

import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder


def holes_and_bosses(s, min_dia=1.5):
    """Cylindrical faces of cadquery shape s: (diameter, axis dir, axis point, is_hole). Hole = surface normal points toward the axis."""
    res = []
    for f in s.Faces():
        ad = BRepAdaptor_Surface(f.wrapped)
        if ad.GetType() != GeomAbs_Cylinder:
            continue
        cy = ad.Cylinder()
        ax = cy.Axis()
        d = ax.Direction()
        p = ax.Location()
        r = cy.Radius()
        if 2 * r < min_dia:
            continue
        dv = np.array([d.X(), d.Y(), d.Z()])
        pv = np.array([p.X(), p.Y(), p.Z()])
        dv = dv * np.sign(dv[np.argmax(abs(dv))])
        try:
            pos = f.positionAt(0.5, 0.5)
            n = f.normalAt(pos)
            q = np.array([pos.x, pos.y, pos.z])
            nn = np.array([n.x, n.y, n.z])
            radial = (q - pv) - dv * np.dot(q - pv, dv)
            hole = float(np.dot(nn, radial)) < 0
        except Exception:
            hole = None
        res.append((2 * r, dv, pv, hole))
    return res


def axis_label(dv):
    i = int(np.argmax(abs(dv)))
    return "XYZ"[i] if abs(dv[i]) > 0.98 else "tilted(%.2f,%.2f,%.2f)" % tuple(dv)


def hole_summary(cyl):
    """Merge faces of one hole; returns (holes text, bosses text, spacings, hole count)."""
    merged = []
    for dia, dv, pv, hole in cyl:
        for m in merged:
            if (
                abs(m[0] - dia) < 0.05
                and abs(abs(np.dot(m[1], dv)) - 1) < 1e-3
                and np.linalg.norm(np.cross(m[1], pv - m[2])) < 0.2
                and m[3] == hole
            ):
                break
        else:
            merged.append([dia, dv, pv, hole])
    holes = [m for m in merged if m[3] is True]
    bosses = [m for m in merged if m[3] is False]

    def fmt(L):
        c = collections.Counter((round(m[0], 1), axis_label(m[1])) for m in L)
        return "; ".join(
            "%d x dia %.1f along %s" % (n, d, ax) for (d, ax), n in sorted(c.items(), key=lambda t: (-t[1], t[0]))
        )

    sp = set()
    for m1, m2 in itertools.combinations(holes, 2):
        if abs(m1[0] - m2[0]) < 0.05 and abs(abs(np.dot(m1[1], m2[1])) - 1) < 1e-3:
            dvec = m2[2] - m1[2]
            dist = np.linalg.norm(dvec - m1[1] * np.dot(dvec, m1[1]))
            if dist > 1:
                sp.add((round(m1[0], 1), round(dist * 2) / 2))
    return fmt(holes), fmt(bosses), sorted(sp)[:12], len(holes)
