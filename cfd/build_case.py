"""Build the jet case in FreeCAD with CfdOF, headless (issue #21): the fl05 duct, the V6 hot end turned 270 degrees and the bed cone as one assembly, the fluid domain around them, a k-omega SST steady case, written as OpenFOAM case folders.

    CFD_ROOT=<repo root> CFD_OUT=<out folder> [CFD_CELL_MM=0.8] [CFD_DESIGN=v2_fs_t35_fl05] FreeCADCmd cfd/build_case.py

(run by `mise run cfd:case`, which starts the pinned FreeCAD image). Everything is in the nozzle frame, millimetres, origin at the nozzle tip, z up. The domain is a box around the nozzle and the mouth, cut at y = CUT_Y_MM through the duct: the passage's opening on that
plane is the inlet (the volume flow of the simulations of the LBM runs), every other face of the box is an open boundary (total pressure 0), the bed is a wall and so is every surface of the duct, the hot end and the cone. It writes the FreeCAD document
(`<out>/jet.FCStd`: open it in FreeCAD with CfdOF on any machine) and the mesh and solver case folders CfdOF makes."""

import math
import os
import re
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD  # noqa: E402
import headless  # noqa: F401,E402  (before CfdOF)
import Part  # noqa: E402
from FreeCAD import Vector  # noqa: E402

NOZZLE_TIP = Vector(325.88, -258.65, 458.45)  # sim/blower.py NOZZLE_TIP, assembly frame
HOT_END_DEGREES = 270.0  # sim/blower.py
BOX_MIN = Vector(-42.0, -22.0, -12.3)  # the bed is 12 mm under the tip; the box holds the whole duct
BOX_MAX = Vector(30.0, 46.0, 30.0)
PLANE_TOLERANCE_MM = 1e-3
MAX_OPENING_MM2 = 2000.0  # the passage's opening is far smaller than the remainder of the entry plane
DUCT_STEP = "designs/split_duct_v0/step/{design}_duct_only.step"
HOT_END_STEP = "data/e3d_v6_grabcad.step"  # the owner's GrabCAD V6 with its heat sink fan duct (sim/v6_grabcad.py, docs/HOT_END.md)
FAN_TO_RIGHT_DEGREES = 0.0  # sim/v6_grabcad.py: the heat sink fan seen from the front (-y): to the right, +x
CONE = dict(
    bed_z=-12.3, top_z=-0.3, top_radius=2.5, slope_degrees=45.0
)  # openlb_case/stock_stl/make_cone_base.py: the bed lowered 12 mm
FLOW_L_S = 0.40  # the duct flow of the 0.5 mm and 0.3 mm LBM runs of fl05 (0.385 to 0.41 L/s)
FOAM_STUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "foam-stub")


def arg(name, default):
    """a setting from the environment (FreeCADCmd reads the command line itself): CFD_ROOT, CFD_OUT, CFD_DESIGN, CFD_CELL_MM, CFD_CORES, CFD_ITERATIONS, CFD_RESIDUAL, CFD_RELAXATION"""
    return os.environ.get("CFD_" + name.lstrip("-").replace("-", "_").upper(), default)


def load_shape(path: str, to_nozzle_frame: bool = True, turn: float = 0.0):
    """a STEP file as one shape in the nozzle frame, the hot end turned about the vertical nozzle axis first"""
    shape = Part.read(path)
    if turn:
        shape = shape.copy()
        shape.rotate(NOZZLE_TIP, Vector(0, 0, 1), turn)
    if to_nozzle_frame:
        shape = shape.copy()
        shape.translate(Vector(-NOZZLE_TIP.x, -NOZZLE_TIP.y, -NOZZLE_TIP.z))
    return shape


def load_hot_end(root: str):
    """the solids of the GrabCAD V6 model in the nozzle frame: the stack turned so the heater block's long part points toward HOT_END_DEGREES, the heat sink duct and its fan to the right seen
    from the front. The same placement as sim/v6_grabcad.py (it cannot be imported here: FreeCAD's Python has no CadQuery), with the roles told apart by the shared sim/v6_roles.py."""
    sys.path.insert(0, os.path.join(root, "sim"))
    import v6_roles

    solids = Part.read(os.path.join(root, HOT_END_STEP)).Solids
    # the tight box: Shape.BoundBox follows the control points of curved surfaces and can be several mm too large
    boxes = [
        (b.XLength, b.YLength, b.ZLength, b.XMin, b.XMax, b.YMin) for b in (s.optimalBoundingBox() for s in solids)
    ]
    placed = []
    for role, index in v6_roles.classify(boxes).items():
        if role in v6_roles.DUCT_ROLES:
            yaw = FAN_TO_RIGHT_DEGREES - v6_roles.FILE_FAN_DEGREES
        else:
            yaw = HOT_END_DEGREES - v6_roles.FILE_BLOCK_LONG_DEGREES
        shape = solids[index].copy()
        shape.rotate(Vector(0, 0, 0), Vector(1, 0, 0), 90)  # the file's nozzle axis (y) becomes up (z)
        shape.rotate(Vector(0, 0, 0), Vector(0, 0, 1), yaw)
        shape.translate(Vector(0, 0, -v6_roles.FILE_TIP_Y))  # the tip is the origin of the nozzle frame
        placed.append(shape)
    return placed


def entry_plane(duct):
    """(point, outward unit normal) of the entry end of the duct: the planar face with an opening (two wires) farthest from the nozzle tip (the mouth is the part of the duct nearest to it)"""
    best = None
    for face in duct.Faces:
        if len(face.Wires) < 2 or not isinstance(face.Surface, Part.Plane):
            continue
        distance = face.CenterOfMass.Length  # the nozzle frame's origin is the tip
        if best is None or distance > best[0]:
            best = (distance, face)
    face = best[1]
    normal = face.normalAt(0, 0)
    if (face.CenterOfMass - duct.CenterOfMass).dot(normal) < 0:
        normal = normal * -1
    return face.CenterOfMass, normal


def build_slab(point, normal, size: float = 400.0):
    """a large block on the outer side of the entry plane: removed from the domain, it closes the passage's entry, so the passage's opening on the slab's face is the inlet"""
    slab = Part.makeBox(size, size, size, Vector(-size / 2, -size / 2, 0))
    slab.rotate(
        Vector(0, 0, 0),
        Vector(0, 0, 1).cross(normal),
        math.degrees(math.acos(max(-1.0, min(1.0, Vector(0, 0, 1).dot(normal))))),
    )
    slab.translate(point)
    return slab


def build_domain(root: str, design: str):
    """(domain shape, the entry plane (point, normal), the duct's point nearest the nozzle tip) in the nozzle frame"""
    duct = load_shape(os.path.join(root, DUCT_STEP.format(design=design)))
    point, normal = entry_plane(duct)
    print("entry plane through", [round(c, 2) for c in point], "normal", [round(c, 3) for c in normal], flush=True)
    hot_end = load_hot_end(root)
    height = CONE["top_z"] - CONE["bed_z"]
    bottom_radius = CONE["top_radius"] + height / math.tan(math.radians(CONE["slope_degrees"]))
    cone = Part.makeCone(bottom_radius, CONE["top_radius"], height, Vector(0, 0, CONE["bed_z"]), Vector(0, 0, 1))
    box = Part.makeBox(BOX_MAX.x - BOX_MIN.x, BOX_MAX.y - BOX_MIN.y, BOX_MAX.z - BOX_MIN.z, BOX_MIN)
    solids = [duct, build_slab(point, normal), *hot_end, cone]
    domain = box
    for solid in solids:
        domain = domain.cut(solid)
        print(
            "cut",
            solid.ShapeType,
            "volume",
            round(solid.Volume, 1),
            "-> domain volume",
            round(domain.Volume, 1),
            "solids",
            len(domain.Solids),
            [round(part.Volume, 1) for part in domain.Solids],
            flush=True,
        )
    mouth = duct.distToShape(Part.Vertex(Vector(0, 0, 0)))[1][0][0]
    return domain, (point, normal), mouth


def classify_faces(domain, entry) -> dict[str, list[str]]:
    """face names (Face1 ...) of the domain by boundary: inlet (the passage's opening in the entry plane), open (the faces of the box), bed, walls (everything else, the rest of the entry plane included)"""
    point, normal = entry
    groups = {"inlet": [], "open": [], "bed": [], "walls": []}
    in_entry_plane = []
    for number, face in enumerate(domain.Faces, start=1):
        box = face.BoundBox
        name = f"Face{number}"
        planar = isinstance(face.Surface, Part.Plane)
        if (
            planar
            and abs((face.CenterOfMass - point).dot(normal)) < PLANE_TOLERANCE_MM
            and abs(face.normalAt(0, 0).dot(normal)) > 0.999
        ):
            in_entry_plane.append((face.Area, name))
        elif (
            planar and abs(box.ZMax - BOX_MIN.z) < PLANE_TOLERANCE_MM and abs(box.ZMin - BOX_MIN.z) < PLANE_TOLERANCE_MM
        ):
            groups["bed"].append(name)
        elif planar and any(
            abs(lo - fixed) < PLANE_TOLERANCE_MM and abs(hi - fixed) < PLANE_TOLERANCE_MM
            for lo, hi, fixed in (
                (box.XMin, box.XMax, BOX_MIN.x),
                (box.XMin, box.XMax, BOX_MAX.x),
                (box.YMin, box.YMax, BOX_MIN.y),
                (box.YMin, box.YMax, BOX_MAX.y),
                (box.ZMin, box.ZMax, BOX_MAX.z),
            )
        ):
            groups["open"].append(name)
        else:
            groups["walls"].append(name)
    in_entry_plane.sort()
    print("faces in the entry plane (area mm2):", [(round(area, 1), name) for area, name in in_entry_plane], flush=True)
    opening = max(
        (entry for entry in in_entry_plane if entry[0] < MAX_OPENING_MM2), default=in_entry_plane[0]
    )  # numerical slivers are smaller, the rest of the plane is far bigger
    groups["inlet"].append(opening[1])
    groups["walls"] += [name for _, name in in_entry_plane if name != opening[1]]
    print({k: len(v) for k, v in groups.items()}, "inlet area mm2", round(opening[0], 1), flush=True)
    return groups


def add_jet_corridor(doc, mesh, mouth, radius: float, relative_length: float) -> tuple[Vector, Vector]:
    """finer cells in a cylinder along the jet: from the mouth lip through the nozzle tip and 10 mm beyond it (cfMesh halves the cell size per level, so the size is the base size over a power of 2)"""
    from CfdOF.Mesh import CfdMeshRefinement

    direction = Vector(0, 0, 0) - mouth
    length = direction.Length + 10.0
    direction.normalize()
    corridor = doc.addObject("Part::Feature", "JetCorridor")
    corridor.Shape = Part.makeCylinder(radius, length, mouth, direction)
    refinement = CfdMeshRefinement.makeCfdMeshRefinement(mesh, "JetRefinement")
    refinement.ShapeRefs = [(corridor, ("Solid1",))]
    refinement.Internal = True
    refinement.RelativeLength = relative_length
    end = mouth + direction * length
    print(
        "jet corridor: radius",
        radius,
        "from",
        [round(c, 2) for c in mouth],
        "length",
        round(length, 1),
        "relative cell size",
        relative_length,
        flush=True,
    )
    return mouth, end


def patch_jet_refinement(out: str, start: Vector, end: Vector, radius: float) -> None:
    """CfdOF writes the corridor as `type insideSurface`, which this cfMesh does not know (valid: box cone hollowCone line sphere): a cone of equal radii does the same, in metres"""
    path = os.path.join(out, "meshCase", "system", "meshDict")
    text = open(path).read()
    metres = lambda v: "(" + " ".join(f"{c / 1000:.6f}" for c in v) + ")"  # noqa: E731
    cone = f"type cone; p0 {metres(start)}; radius0 {radius / 1000:.6f}; p1 {metres(end)}; radius1 {radius / 1000:.6f};"
    patched = re.sub(r'type insideSurface;\s*closedSurfaceFile "[^"]*";', cone, text)
    if patched == text:
        raise RuntimeError("meshDict has no insideSurface refinement to replace")
    open(path, "w").write(patched)


def main() -> None:
    root = os.path.abspath(arg("--root", os.getcwd()))
    out = os.path.abspath(arg("--out", os.path.join(root, "cfd", "out")))
    design = arg("--design", "v2_fs_t35_fl05")
    cell_mm = arg("--cell-mm", "0.8")
    jet_mm = float(arg("--jet-refine-mm", "0"))
    jet_radius = float(arg("--jet-radius-mm", "6"))
    os.makedirs(out, exist_ok=True)
    domain, entry, mouth = build_domain(root, design)
    groups = classify_faces(domain, entry)

    doc = FreeCAD.newDocument("jet")
    part = doc.addObject("Part::Feature", "Domain")
    part.Shape = domain
    doc.recompute()

    from CfdOF import CfdAnalysis, CfdTools
    from CfdOF.Mesh import CfdMesh, CfdMeshTools
    from CfdOF.Solve import (
        CfdCaseWriterFoam,
        CfdFluidBoundary,
        CfdFluidMaterial,
        CfdInitialiseFlowField,
        CfdPhysicsSelection,
        CfdSolverFoam,
    )

    prefs = CfdTools.getPreferencesLocation()
    FreeCAD.ParamGet(prefs).SetString("InstallationPath", FOAM_STUB)
    FreeCAD.ParamGet(prefs).SetBool("UseDocker", False)
    FreeCAD.ParamGet(prefs).SetBool("AppendDocNameToOutputPath", False)

    analysis = CfdAnalysis.makeCfdAnalysis("CfdAnalysis")
    CfdTools.setActiveAnalysis(analysis)
    analysis.OutputPath = out
    physics = CfdPhysicsSelection.makeCfdPhysicsSelection()
    analysis.addObject(physics)
    physics.Time, physics.Flow, physics.Turbulence, physics.TurbulenceModel = (
        "Steady",
        "Isothermal",
        "RANS",
        "kOmegaSST",
    )
    initial = CfdInitialiseFlowField.makeCfdInitialFlowField()
    analysis.addObject(initial)
    initial.PotentialFlowP = True
    initial.UseOutletPValue = False
    material = CfdFluidMaterial.makeCfdFluidMaterial("Air")
    analysis.addObject(material)
    material.Material = {"Name": "Air", "Density": "1.2 kg/m^3", "DynamicViscosity": "0.000018 kg/m/s"}
    boundaries = (
        ("inlet", "inlet", "volumetricFlowRateInlet", groups["inlet"]),
        ("open", "open", "totalPressureOpening", groups["open"]),
        ("bed", "wall", "fixedWall", groups["bed"]),
        ("walls", "wall", "fixedWall", groups["walls"]),
    )
    for name, kind, sub, faces in boundaries:
        if not faces:
            continue
        bc = CfdFluidBoundary.makeCfdFluidBoundary(name)
        analysis.addObject(bc)
        bc.BoundaryType, bc.BoundarySubType = kind, sub
        if name == "inlet":
            bc.VolFlowRate = f"{FLOW_L_S * 1e-3} m^3/s"
        if name == "open":
            bc.Pressure = 0.0
        bc.ShapeRefs = [(part, tuple(faces))]
    mesh = CfdMesh.makeCfdMesh("mesh")
    analysis.addObject(mesh)
    mesh.Part = part
    mesh.MeshUtility = "cfMesh"
    mesh.CharacteristicLengthMax = f"{cell_mm} mm"
    corridor_ends = add_jet_corridor(doc, mesh, mouth, jet_radius, jet_mm / float(cell_mm)) if jet_mm > 0 else None
    solver = CfdSolverFoam.makeCfdSolverFoam()
    analysis.addObject(solver)
    solver.MaxIterations = int(
        arg("--iterations", "1000")
    )  # (the EndTime property is the transient one: setting it did nothing, the run went to CfdOF's 2000)
    solver.ConvergenceTol = float(arg("--residual", "1e-3"))
    relaxation = float(arg("--relaxation", "0.7"))
    solver.URelaxation = relaxation
    solver.TurbulenceRelaxation = relaxation
    cores = int(arg("--cores", "1"))
    solver.Parallel = (
        cores > 1
    )  # simpleFoam on one core is the long part of a fine mesh; CfdOF writes decomposePar, mpiexec and reconstructPar into Allrun
    solver.ParallelCores = max(cores, 2)
    solver.InputCaseName = "case"
    mesh.CaseName = "meshCase"
    doc.recompute()
    doc.saveAs(os.path.join(out, "jet.FCStd"))

    cart_mesh = CfdMeshTools.CfdMeshTools(mesh)
    mesh.Proxy.cart_mesh = cart_mesh
    cart_mesh.writeMesh()
    CfdCaseWriterFoam.CfdCaseWriterFoam(analysis).writeCase()
    if corridor_ends:
        patch_jet_refinement(out, *corridor_ends, jet_radius)
    print("case written to", out, sorted(os.listdir(out)))


try:
    main()
except Exception:
    traceback.print_exc()
    sys.exit(1)
