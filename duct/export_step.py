"""STEP export (true B-rep, assembly frame mm: same coordinates as the STEP files in data/hybrid_v2) of finished pro_like designs: the duct only (outer solid minus air passage minus nothing else). usage: python -I duct/export_step.py <outdir> d0 d1 ..."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, HERE)
import base_v2_cq
import cadquery as cq
import pro_like_cq

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for n in sys.argv[2:]:
    P = json.load(open("duct/params/%s.json" % n))
    parts = (base_v2_cq if P.get("builder") == "base_v2" else pro_like_cq).build(P)
    air = parts["air"]
    if "fins" in parts:
        air = air.cut(parts["fins"])
    duct = parts["outer"].cut(air)
    s = duct.val()
    print(
        n,
        "valid",
        s.isValid(),
        "solids",
        len(duct.solids().vals()),
        "volume %.0f mm3" % s.Volume(),
        "faces",
        len(duct.faces().vals()),
    )
    if s.isValid():
        cq.exporters.export(duct, os.path.join(out, "%s_duct_only.step" % n))
        print("  wrote", os.path.join(out, "%s_duct_only.step" % n))
