"""Headless OrcaSlicer: slice an STL (optionally rotated to a print orientation) with the BigBox profiles and report support/time/filament from the G-code.
usage: python3 orca/slice.py <label> <stl> [<stl> ...] [--up x,y,z] [--no-support] [--out orca/out | --design <name>]
--up: the direction that should point up on the build plate (default: as modelled). Several STLs are unioned into one object file first (base + duct)."""

import argparse
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/home/claude/workspace/third_party/orca-2.4.2"
APP = ROOT + "/squashfs-root"
ap = argparse.ArgumentParser()
ap.add_argument("label")
ap.add_argument("stl", nargs="+")
ap.add_argument("--up", default=None)
ap.add_argument("--no-support", action="store_true")
ap.add_argument(
    "--air",
    default=None,
    help="air-passage solid STL (same frame as the part STL): reports support inside vs outside the passages",
)
ap.add_argument("--support-angle", default=None, help="override support_threshold_angle (deg)")
ap.add_argument("--out", default=os.path.join(HERE, "out"))
ap.add_argument(
    "--design",
    default=None,
    help="name of a design in duct/params: the slice goes to its design directory duct/out/d/<id>/slice/<label>/ (managed with the rest of the design, see duct/artifacts.py) instead of orca/out/<label>/",
)
a = ap.parse_args()
if a.design:
    sys.path.insert(0, os.path.join(HERE, "..", "duct"))
    from geom import paths as PA

    a.out = PA.slice_dir(a.design, create=True)
import numpy as np
import trimesh

os.makedirs(a.out, exist_ok=True)
work = os.path.join(a.out, a.label)
os.makedirs(work, exist_ok=True)
m = trimesh.util.concatenate([trimesh.load(f) for f in a.stl])
air = trimesh.load(a.air) if a.air else None
Rm = np.eye(3)
if a.up:
    up = np.array([float(v) for v in a.up.split(",")])
    up /= np.linalg.norm(up)
    z = up
    x = np.cross(z, [0.3, 0.5, 0.8])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    Rm = np.stack([x, y, z])
    m.vertices = m.vertices @ Rm.T
off = np.array([m.vertices[:, 0].mean(), m.vertices[:, 1].mean(), m.vertices[:, 2].min()])
m.vertices -= off
m.vertices += [150, 100, 0]
if air is not None:
    air.vertices = air.vertices @ Rm.T - off + [150, 100, 0]  # centre on the 300x200 bed, sit on it
stl = os.path.join(work, "part.stl")
m.export(stl)
prof = os.path.join(HERE, "profiles")
proc = json.load(open(prof + "/process.json"))
if a.no_support or a.support_angle:
    if a.no_support:
        proc["enable_support"] = "0"
    if a.support_angle:
        proc["support_threshold_angle"] = str(a.support_angle)
    json.dump(proc, open(work + "/process.json", "w"))
    procf = work + "/process.json"
else:
    procf = prof + "/process.json"
env = dict(os.environ, LC_ALL="C", APPDIR=APP, LD_LIBRARY_PATH="%s/lib/orca-runtime:%s/bin:%s/stubs" % (APP, APP, ROOT))
env.pop("DISPLAY", None)
cmd = [
    APP + "/bin/orca-slicer",
    "--slice",
    "0",
    "--load-settings",
    prof + "/machine.json;" + procf,
    "--load-filaments",
    prof + "/filament.json",
    "--outputdir",
    work,
    "--arrange",
    "0",
    "--allow-newer-file",
    stl,
]
r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=1200)  # noqa: S603 - cmd is the OrcaSlicer path and the part files above
log = r.stdout + r.stderr
open(work + "/orca.log", "w").write(log)
gc = [f for f in os.listdir(work) if f.endswith(".gcode")]
if r.returncode != 0 or not gc:
    print("slicing failed (exit %s); log tail:\n%s" % (r.returncode, "\n".join(log.strip().splitlines()[-12:])))
    sys.exit(1)
g = os.path.join(work, gc[0])
typ = "none"
rel = True
pos_e = 0.0
vol = {}
layers = 0
t_est = None
fil_g = None
fil_mm = None
maxz = 0.0
area = math.pi * (1.75 / 2) ** 2
cx = cy = cz = 0.0
sup_seg = []
for line in open(g, errors="ignore"):
    if line.startswith(";TYPE:"):
        typ = line[6:].strip()
        continue
    if line.startswith("; estimated printing time"):
        t_est = line.split("=")[-1].strip()
    elif line.startswith("; total filament weight") or line.startswith("; filament used [g]"):
        fil_g = line.split("=")[-1].strip()
    elif line.startswith("; total layers count"):
        layers = line.split("=")[-1].strip()
    if line.startswith("M82"):
        rel = False
    elif line.startswith("M83"):
        rel = True
    elif line.startswith("G92") and "E" in line:
        mm = re.search(r"E(-?[\d.]+)", line)
        pos_e = float(mm.group(1)) if mm else 0.0
    elif line.startswith(("G1", "G0")) and " E" in line:
        mm = re.search(r" E(-?[\d.]+)", line)
        mx = re.search(r" X(-?[\d.]+)", line)
        my = re.search(r" Y(-?[\d.]+)", line)
        mz = re.search(r" Z(-?[\d.]+)", line)
        nx = float(mx.group(1)) if mx else cx
        ny = float(my.group(1)) if my else cy
        nz = float(mz.group(1)) if mz else cz
        if mm:
            e = float(mm.group(1))
            de = e if rel else e - pos_e
            if not rel:
                pos_e = e
            if de > 0 and (
                mx or my
            ):  # E-only moves are the filament pushed back after a retraction, not deposited material
                vol[typ] = vol.get(typ, 0.0) + de * area
                if "upport" in typ:
                    sup_seg.append(((cx + nx) / 2, (cy + ny) / 2, nz - 0.15, de * area))
        cx, cy, cz = nx, ny, nz
tot = sum(vol.values())
sup = sum(v for k, v in vol.items() if "upport" in k)
part = tot - sup
res = dict(
    label=a.label,
    layers=layers,
    est_time=t_est,
    filament_g=fil_g,
    extruded_mm3=round(tot),
    support_mm3=round(sup),
    part_mm3=round(part),
    support_pct_of_part=round(100 * sup / part, 1) if part else None,
    by_feature={k: round(v) for k, v in sorted(vol.items(), key=lambda kv: -kv[1])},
)
if air is not None and sup_seg:
    T = air.triangles
    sg = np.array(sup_seg)
    inside = np.zeros(len(sg), bool)
    for i in range(0, len(sg), 400):  # generalised winding number of the air solid at each support midpoint
        v = T[None] - sg[i : i + 400, None, None, :3]
        nn = np.linalg.norm(v, axis=3)
        A, B, C = v[..., 0, :], v[..., 1, :], v[..., 2, :]
        num = np.einsum("ijk,ijk->ij", A, np.cross(B, C))
        den = (
            nn[..., 0] * nn[..., 1] * nn[..., 2]
            + np.einsum("ijk,ijk->ij", A, B) * nn[..., 2]
            + np.einsum("ijk,ijk->ij", B, C) * nn[..., 0]
            + np.einsum("ijk,ijk->ij", C, A) * nn[..., 1]
        )
        inside[i : i + 400] = np.abs(2 * np.arctan2(num, den).sum(1) / (4 * np.pi)) > 0.5
    res["support_inside_passage_mm3"] = round(float(sg[inside, 3].sum()))
    res["support_outside_mm3"] = round(float(sg[~inside, 3].sum()))
json.dump(res, open(work + "/result.json", "w"), indent=1)
print(json.dumps(res, indent=1))
