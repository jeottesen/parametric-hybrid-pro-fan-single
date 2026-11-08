"""Pull a printhead out of an E3D BigBox assembly STEP, in the assembly's own frame, one STL per solid (data/<name>/*.stl) + manifest.json.
The STEP is third-party (ConnorM2009, CC BY-NC): outputs stay in git-ignored data/.
usage: python -I extract_head.py <assembly.step> <preset: hybrid|pro> <outdir>      (about 0.9 GB for an 80 MB STEP; SIM_MEM_GB=5)"""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sim"))
import memcap; memcap.apply()
import numpy as np, trimesh, cadquery as cq
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.TopLoc import TopLoc_Location
PRESETS = {
 "hybrid": [r"^Hybrid_v1\.1\.0\. X Carriage", r"^Hybrid_v1\.1\.0\._Bearing Trap (Front|Rear)", r"^Hybrid_v1\.1\.0\._Ir Mount", r"^Hybrid_v1\.1\.0\._Fan Mount", r"^4020fan", r"^E3D V6 Hotend"],
 "pro": [r"^X Carriage v1", r"^Fan Bracket (Outlet|Inlet)", r"^4020fan", r"^E3D V6 Hotend"],
}
def name_of(l):
    a = TDataStd_Name(); return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else ""
src, preset, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True); KEEP = PRESETS[preset]
rd = STEPCAFControl_Reader(); rd.SetColorMode(True); rd.SetNameMode(True); Interface_Static.SetCVal_s("xstep.cascade.unit", "MM")
if rd.ReadFile(src) != IFSelect_RetDone: sys.exit("cannot read " + src)
doc = TDocStd_Document(TCollection_ExtendedString("XmXCAF")); rd.Transfer(doc); st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
found = []
def walk(lbl, loc, path, keep):
    comps = TDF_LabelSequence(); st.GetComponents_s(lbl, comps)
    for i in range(1, comps.Length() + 1):
        c = comps.Value(i); ref = TDF_Label(); st.GetReferredShape_s(c, ref)
        nm = name_of(ref) or name_of(c); l2 = loc.Multiplied(st.GetLocation_s(c)); p = path + [nm]
        k = keep or (len(path) == 1 and any(re.search(r, nm) for r in KEEP))
        if st.IsAssembly_s(ref): walk(ref, l2, p, k)
        elif k: found.append((" / ".join(p[1:]), st.GetShape_s(ref).Moved(l2)))
free = TDF_LabelSequence(); st.GetFreeShapes(free)
for i in range(1, free.Length() + 1): t = free.Value(i); walk(t, TopLoc_Location(), [name_of(t)], False)
man = []
for n, (path, sh) in enumerate(found):
    s = cq.Shape.cast(sh); v, tri = s.tessellate(0.03, 0.2)
    m = trimesh.Trimesh(np.array([[q.x, q.y, q.z] for q in v]), np.array(tri), process=True)
    fn = f"{n:02d}_" + re.sub(r"[^A-Za-z0-9]+", "_", path)[:60] + ".stl"; m.export(f"{out}/{fn}"); cq.exporters.export(cq.Workplane(obj=s), f"{out}/{fn[:-4]}.step")
    man.append({"file": fn, "path": path, "watertight": bool(m.is_watertight), "bounds": m.bounds.round(2).tolist()}); print(fn, m.bounds.round(1).tolist())
json.dump(man, open(f"{out}/manifest.json", "w"), indent=1)
