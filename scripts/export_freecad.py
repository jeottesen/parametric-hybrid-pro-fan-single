"""STEP assemblies for FreeCAD (CfdOF etc.): stock Hybrid mount and BB Dual shroud, corrected fan pose, in the Hybrid v2 assembly frame (mm, Z up, nozzle tip of the right V6 at x 325.9, y -258.7, z 458.4).
B-rep solids from the E3D STEP where they exist; the BB Dual shroud only exists as a mesh, so it is written as a faceted solid (and as an STL). usage: python -I export_freecad.py"""
import os, sys, json, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh, cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from designs import DESIGNS, fan_frame, YLOC, AX
OUT = "freecad"; os.makedirs(OUT, exist_ok=True)
def load(f): return cq.Shape.cast(cq.importers.importStep(f).val().wrapped)
H = "data/hybrid_v2/"
carriage, trap_f, trap_r, ir, mount = (load(H + n) for n in ("04_Hybrid_v1_1_0_X_Carriage_v1.step", "05_Hybrid_v1_1_0_Bearing_Trap_Front_v1.step", "06_Hybrid_v1_1_0_Bearing_Trap_Rear_v1.step", "07_Hybrid_v1_1_0_Ir_Mount_v1.step", "08_Hybrid_v1_1_0_Fan_Mount_v1.step"))
v6 = {k: load(H + f) for k, f in (("v6_heat_break", "00_E3D_V6_Hotend_v1_Heat_Break_E3D_V6_Heat_Break_v3.step"), ("v6_heater_block", "01_E3D_V6_Hotend_v1_Heater_Block_E3D_V6_Heater_Block_v5.step"), ("v6_heatsink", "02_E3D_V6_Hotend_v1_HeatSink_E3D_V6_HeatSink_v4.step"), ("v6_nozzle", "03_E3D_V6_Hotend_v1_Nozzle_E3D_V6_Nozzle_v5_Component1.step"))}
noz = v6["v6_nozzle"].BoundingBox(); NX, NY, TIP = (noz.xmin + noz.xmax) / 2, (noz.ymin + noz.ymax) / 2, noz.zmin
D = DESIGNS["stock_owner7_s0"]; R, t = fan_frame(D)                                 # fan pose: back face on the clamp ledge (7.0 mm deeper than the file), slot travel 0
def blower(shift):                                                                  # owner's hollow 4020 blower (B-rep) in the fan frame
    b = load("/home/claude/workspace/herome-analysis/fan/blower.step"); pl = cq.Plane(origin=tuple(t + shift), xDir=tuple(R[:, 0]), normal=tuple(R[:, 2])); return b.moved(cq.Location(pl))
def stl_to_solid(path):
    m = trimesh.load(path); sew = BRepBuilderAPI_Sewing(1e-4)
    for f in m.faces:
        p = BRepBuilderAPI_MakePolygon(); [p.Add(gp_Pnt(*map(float, m.vertices[i]))) for i in f]; p.Close(); sew.Add(BRepBuilderAPI_MakeFace(p.Wire()).Face())
    sew.Perform(); sh = sew.SewedShape(); ex = TopExp_Explorer(sh, TopAbs_SHELL); out = cq.Shape.cast(sh)
    if ex.More():
        try: out = cq.Shape.cast(BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(ex.Current())).Solid())
        except Exception: pass
    return out
COL = {"carriage": (.9, .55, .1), "trap": (.7, .45, .25), "ir": (.2, .65, .25), "mount": (.15, .4, .9), "shroud": (.15, .4, .9), "fan": (.3, .3, .3), "v6": (.8, .8, .85), "nozzle": (.9, .75, .1), "bed": (.8, .9, 1.0)}
def bed():
    bz = TIP - 0.3; return cq.Workplane("XY").box(120, 120, 4, centered=(True, True, False)).translate((NX, NY, bz - 4)).val()
def add(a, shape, name, col): a.add(shape, name=name, color=cq.Color(*COL[col]))
# ---- stock mount assembly (slot travel 0, i.e. the file position of the mount) ----
a = cq.Assembly(name="stock_mount_assembly")
for nm, sh, c in (("x_carriage", carriage, "carriage"), ("bearing_trap_front", trap_f, "trap"), ("bearing_trap_rear_clamp", trap_r, "trap"), ("ir_mount", ir, "ir"), ("fan_mount_stock", mount, "mount")): add(a, sh, nm, c)
add(a, blower(np.zeros(3)), "blower_4020_hollow", "fan")
for k, sh in v6.items(): add(a, sh, k, "nozzle" if k == "v6_nozzle" else "v6")
add(a, bed(), "bed_plane_0p3mm_under_tip", "bed"); a.save(OUT + "/stock_mount_assembly.step"); print("wrote stock_mount_assembly.step")
# ---- BB Dual shroud assembly: shroud + fan + 3 mm slot travel, V6 turned 270 deg about the nozzle axis ----
S_TRAVEL = 3.0; sh_vec = S_TRAVEL * YLOC
shroud_mesh = trimesh.load("data/alt/assembly3/shroud_zs-1.stl"); shroud_mesh.apply_translation(sh_vec); shroud_mesh.export(OUT + "/bbdual_shroud_slot3mm.stl")
shroud = stl_to_solid(OUT + "/bbdual_shroud_slot3mm.stl")
b = cq.Assembly(name="bbdual_shroud_assembly")
for nm, sh, c in (("x_carriage", carriage, "carriage"), ("bearing_trap_front", trap_f, "trap"), ("bearing_trap_rear_clamp", trap_r, "trap"), ("ir_mount", ir, "ir")): add(b, sh, nm, c)
add(b, shroud, "bbdual_fan_shroud_slot3mm", "shroud"); add(b, blower(sh_vec), "blower_4020_hollow", "fan")
for k, sh in v6.items(): add(b, sh.rotate(cq.Vector(NX, NY, 0), cq.Vector(NX, NY, 1), 270), k, "nozzle" if k == "v6_nozzle" else "v6")
add(b, bed(), "bed_plane_0p3mm_under_tip", "bed"); b.save(OUT + "/bbdual_shroud_assembly_slot3mm.step"); print("wrote bbdual_shroud_assembly_slot3mm.step")
# ---- the numbers needed to set up a CFD case on the machine ----
n0 = R @ np.array([0.0, -1.0, 0.0]); ctr = t + R @ np.array([-5.0, -17.3, 10.0])
json.dump({"frame": "Hybrid v2 assembly frame, mm, Z up", "nozzle_axis_xy_mm": [round(NX, 2), round(NY, 2)], "nozzle_tip_z_mm": round(TIP, 2), "bed_plane_z_mm": round(TIP - 0.3, 2),
           "fan_inlet": {"note": "velocity inlet: 27 x 18 mm rectangle just outside the blower's outlet face, flow along the normal; imposed flow 1.43 L/s = 2.94 m/s", "centre_mm": ctr.round(2).tolist(), "normal_flow_direction": n0.round(4).tolist(),
                         "in_plane_axis_long_27mm": R[:, 0].round(4).tolist(), "in_plane_axis_short_18mm": R[:, 2].round(4).tolist(), "area_mm2": 486, "speed_m_s": 2.938, "flow_L_s": 1.428},
           "probe_box_mm": {"note": "centred on the nozzle axis", "half_width": 10.0, "z_from": round(TIP - 0.3 + 0.3, 2), "z_to": round(TIP - 0.3 + 5.3, 2)},
           "suggested_domain_mm": {"x": [268, 346], "y": [-298, -194], "z": [round(TIP - 0.3 - 2, 2), round(TIP + 38, 2)], "note": "bed below, solid lid on top, the four side faces open"},
           "fan_pose": "blower back face on the clamp ledge; slot travel s moves mount+fan+shroud together along (0, 0.42262, 0.90631) by s mm (stock mount file position s=0; BB Dual shroud shown at s=3)",
           "v6_note": "BB Dual assembly: V6 turned 270 deg about the nozzle axis so it clears the shroud"}, open(OUT + "/cfd_setup.json", "w"), indent=1)
print("nozzle axis", round(NX, 2), round(NY, 2), "tip z", round(TIP, 2))
