"""Slope test pieces for the Orca support-angle convention (DESIGN.md R5.2). usage (lbm venv): python -I duct/overhang_tests.py <outdir>
Each piece: a 10 mm wide lean-to whose underside slopes theta degrees from horizontal (theta = 25, 40, 50), sitting on the bed."""

import math
import os
import sys

import manifold3d as m3
import numpy as np
import trimesh

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for th in (25, 40, 50):
    h = 5 + 20 * math.tan(math.radians(th))
    prof = [(0, 0), (8, 0), (8, 5), (28, h), (28, h + 4), (0, h + 4)]
    cs = m3.CrossSection([np.array(prof, float)])
    x = cs.extrude(10) if hasattr(cs, "extrude") else m3.Manifold.extrude(cs, 10)  # profile in XY, extruded along Z
    me = x.to_mesh()
    m = trimesh.Trimesh(me.vert_properties[:, :3].astype(float), me.tri_verts)
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))  # profile now in XZ, up = Z
    m.vertices -= [0, 0, m.vertices[:, 2].min()]
    m.export(os.path.join(out, "slope%d.stl" % th))
    print(th, m.is_watertight, round(m.volume), m.bounds.round(1).tolist())
