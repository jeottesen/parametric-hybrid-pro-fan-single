# Review brief: geometry of the stock Hybrid fan duct (raw data, no conclusions)

## Why this exists
We want to design a parametric 3D-printed print-cooling duct for one hotend of a printer whose stock fan mount ("Fan_Mount", from the E3D BigBox Hybrid printhead model) has a fan duct with TWO outputs. The owner's statements (taken as given, not verified by us):
- The stock Hybrid printhead is a dual-V6 design; the owner has only ONE V6 installed.
- Our single nozzle is the "right V6 when looking from the front of the printer", the one far from the IR (probe) bracket.
- Plan: keep one side of the stock duct, drop the other output, and scale that one side so it takes the WHOLE fan outlet instead of half of it.
We want an independent reading of the geometry below before we choose parameters. Please do not assume anything we have not stated; derive it from the data.

## Frames and conventions
- Assembly frame: mm, Z up. The nozzle tip is at assembly (325.88, -258.65, 458.45). "Nozzle frame" = assembly minus that point (origin on the nozzle axis at the tip, +z up; the bed plane is 0.3 mm below the tip). The nozzle axis is vertical. Which assembly direction is the printer's "front" is NOT established; we have only assumed front = -Y (the side opposite the fan), and "looking from the front" would then put +X on the right. Please check that against the data if you can (IR bracket, carriage, fan positions below).
- Fan-local frame (used for all duct measurements below): x,y across the 40.4 mm fan face, z along the fan screw axis. The blower outlet is the rectangle x -18.5..8.5, z 1..19 (27 x 18 mm) at y = -17; air leaves toward -y. The duct part is everything of the mount with y < -20.5 (the part with y > -20.5 is a ring plate that carries the fan and is not under study).
- Fan-local -> assembly: assembly = R @ local + t with R = [[-1,0,0],[0,0.42262,0.90631],[0,0.90631,-0.42262]], t = (302.1119, -232.68016, 499.60655). So assembly x = 302.1119 - x_local, i.e. nozzle-frame x = -x_local - 23.77 exactly. The nozzle tip in fan-local coordinates is (-23.8, -48.3, -13.1) and the nozzle axis (pointing up the hotend) in fan-local is (0, 0.906, -0.423). The fan-local flow direction -y maps to assembly (0, -0.423, -0.906): mostly down, slightly toward -Y.
- Section method: the mount STL is cut by planes y = const (giving x-z outlines) or x = const (y-z outlines). Material = even-odd combination of all closed loops; "air cells" = closed holes inside the material polygon (a channel that is open to the outside, like the arch at the divider, does not show up as a cell).

## Other facts about the assembly (nozzle frame, mm)
- Parts' bounding boxes: X carriage x -56..14, y -39..40, z 51..79 (vertex centroid x -19.7). Bearing trap A x -52..-7, y -43..-17 (z 51..77). Bearing trap B x -55..14, y 18..49. IR mount x -68..-56, y -16..17, z 7..74 (centroid x -60.7). Fan mount x -50..10, y 12..63, z 0..63.
- The single V6 is at x = 0, y = 0 (heater block section about 23 x 16 mm in x,y at z about 6 to 13; fin stack above).
- The fan mount duct part (y_local < -20.5) occupies, in the nozzle frame, x -47.7..10.3, y 12.2..42.5, z -0.1..19.7. It does not surround the nozzle; it lies on the +Y side of it.
- The fan-local divider between the duct's two halves is at x_local = -5.1 (= nozzle-frame x -18.7).
- Fan-local x of -30, -12.4, -5.1, 2.5 correspond to nozzle-frame x of 6.2, -11.4, -18.7, -26.3.

## Measurements below (from stock_duct/measure_output.txt and stock_duct/branch_stations.csv)
"Branch" in branch_stations.csv means the air cells with x_local < -5.1. The other half (x_local > -5.1) is a mirror-like twin with its own cells; its numbers are not tabulated. measure_output.txt lists, for sections at y = -23, -26, -29, -32 (x,z outlines): straight edges longer than 2 mm (length, angle from +x in the x-z plane, endpoints) and fitted circular arcs (radius, centre, sweep); then the gap between the two cells of the x_local < -5.1 side at z = 9.5 versus y; then the same edge/arc listing for the long section x = -12.4 (columns are y,z there, angles are from +y). Ring 0/1/2/... are the separate closed loops of a section (outer boundary and holes), numbering arbitrary. Duct exit end: at y about -38.5 the x_local < -5.1 side shows one small cell x -32.1..-24.5, z -2.0..2.4.

Full numeric data follow.

## measure_output.txt
```
=== section y = -23 (x,z), branch side only
  ring 0 straight  len   3.8  angle    0.0 deg  (-12.8,1.1) -> (-16.5,1.1)
  ring 0 straight  len   2.8  angle   63.4 deg  (-19.9,1.1) -> (-18.7,3.6)
  ring 0 straight  len  15.3  angle   63.4 deg  (-18.1,4.8) -> (-11.2,18.5)
  ring 0 straight  len   2.6  angle    0.0 deg  (-11.1,18.8) -> (-8.5,18.8)
  ring 0 straight  len   3.0  angle    0.0 deg  (-8.5,18.8) -> (-5.6,18.8)
  ring 0 straight  len   9.8  angle   90.0 deg  (-5.6,18.5) -> (-5.6,8.7)
  ring 0 arc       radius  33.7  centre (28.2,18.6)  sweep ~  0 deg  (fit rms 0.00)
  ring 2 straight  len   2.6  angle    0.0 deg  (-6.2,0.6) -> (-3.6,0.6)
  ring 2 straight  len   5.8  angle    0.0 deg  (8.0,-0.9) -> (13.8,-0.9)
  ring 2 straight  len   3.1  angle   90.0 deg  (13.8,1.9) -> (13.8,5.1)
  ring 2 straight  len   6.9  angle   90.0 deg  (13.8,5.9) -> (13.8,12.8)
  ring 2 straight  len   4.7  angle    0.0 deg  (12.0,20.8) -> (7.2,20.8)
  ring 2 straight  len  29.8  angle    0.0 deg  (7.2,20.8) -> (-22.6,20.8)
  ring 2 straight  len   4.8  angle   90.0 deg  (-25.3,7.0) -> (-25.3,2.1)
  ring 2 straight  len   2.1  angle   90.0 deg  (-25.3,2.1) -> (-25.3,0.1)
  ring 2 straight  len   6.3  angle    0.0 deg  (-25.3,-0.9) -> (-19.0,-0.9)
  ring 2 straight  len   2.4  angle  180.0 deg  (-13.2,-0.9) -> (-10.8,-0.9)
  ring 2 arc       radius   3.6  centre (-3.2,-3.1)  sweep ~ 73 deg  (fit rms 0.14)
  ring 2 arc       radius  15.8  centre (-38.7,20.5)  sweep ~ 36 deg  (fit rms 0.12)
  ring 4 straight  len   5.6  angle   90.0 deg  (-22.5,12.5) -> (-22.5,6.9)
  ring 4 straight  len   2.2  angle   90.0 deg  (-22.5,6.9) -> (-22.5,4.7)
  ring 4 straight  len   5.2  angle   63.4 deg  (-21.1,1.1) -> (-18.7,5.8)
  ring 4 straight  len  12.5  angle   63.4 deg  (-17.9,7.4) -> (-12.4,18.5)
  ring 4 straight  len   4.8  angle    0.0 deg  (-12.2,18.8) -> (-17.1,18.8)
  ring 4 straight  len   3.9  angle    0.0 deg  (-17.1,18.8) -> (-21.0,18.8)
  ring 4 arc       radius  16.7  centre (-37.7,19.5)  sweep ~ 22 deg  (fit rms 0.01)
=== section y = -26 (x,z), branch side only
  ring 0 straight  len   2.1  angle  180.0 deg  (-5.6,2.3) -> (-3.6,2.3)
  ring 0 straight  len  13.3  angle    0.0 deg  (3.5,-1.5) -> (16.8,-1.5)
  ring 0 straight  len   2.5  angle   90.0 deg  (16.8,-1.5) -> (16.8,0.9)
  ring 0 straight  len   4.1  angle   90.0 deg  (16.8,0.9) -> (16.8,5.0)
  ring 0 straight  len   6.7  angle   90.0 deg  (16.8,5.0) -> (16.8,11.7)
  ring 0 straight  len  12.5  angle  180.0 deg  (13.1,20.4) -> (0.6,20.4)
  ring 0 straight  len  23.7  angle    0.0 deg  (0.6,20.4) -> (-23.1,20.4)
  ring 0 straight  len   2.6  angle   49.1 deg  (-26.6,12.1) -> (-28.3,10.1)
  ring 0 straight  len   4.7  angle   90.0 deg  (-28.3,10.1) -> (-28.3,5.4)
  ring 0 straight  len   4.7  angle   90.0 deg  (-28.3,5.4) -> (-28.3,0.7)
  ring 0 straight  len   2.3  angle   90.0 deg  (-28.3,0.7) -> (-28.3,-1.5)
  ring 0 straight  len  14.3  angle    0.0 deg  (-28.3,-1.5) -> (-14.0,-1.5)
  ring 0 arc       radius  15.4  centre (28.4,21.8)  sweep ~ 36 deg  (fit rms 0.00)
  ring 0 arc       radius  15.4  centre (-38.4,22.0)  sweep ~ 34 deg  (fit rms 0.00)
  ring 0 arc       radius   4.7  centre (-6.3,-2.3)  sweep ~ 89 deg  (fit rms 0.02)
  ring 3 straight  len   2.7  angle   90.0 deg  (-5.6,7.5) -> (-5.6,10.2)
  ring 3 straight  len   2.9  angle  179.9 deg  (-5.6,18.3) -> (-8.5,18.3)
  ring 3 straight  len   3.7  angle    0.0 deg  (-8.5,18.3) -> (-12.2,18.3)
  ring 3 straight  len   5.4  angle   63.4 deg  (-12.4,17.9) -> (-14.8,13.0)
  ring 3 straight  len   7.7  angle   63.4 deg  (-16.9,8.9) -> (-20.3,2.0)
  ring 3 straight  len   5.0  angle    0.0 deg  (-21.1,0.5) -> (-16.0,0.5)
  ring 4 straight  len   4.1  angle    0.0 deg  (-21.0,18.3) -> (-16.8,18.3)
  ring 4 straight  len   3.4  angle  180.0 deg  (-16.8,18.3) -> (-13.4,18.3)
  ring 4 straight  len   2.3  angle   63.4 deg  (-13.3,18.3) -> (-14.4,16.2)
  ring 4 straight  len   5.1  angle   63.4 deg  (-17.4,10.2) -> (-19.7,5.6)
  ring 4 straight  len   2.6  angle   63.4 deg  (-19.7,5.6) -> (-20.8,3.3)
  ring 4 straight  len   3.1  angle   63.4 deg  (-20.8,3.3) -> (-22.2,0.5)
  ring 4 straight  len   2.6  angle    0.0 deg  (-22.9,0.5) -> (-25.5,0.5)
  ring 4 straight  len   2.4  angle   90.0 deg  (-25.5,1.6) -> (-25.5,4.1)
  ring 4 straight  len   6.1  angle   90.0 deg  (-25.5,4.1) -> (-25.5,10.1)
  ring 4 arc       radius  17.7  centre (-38.3,22.4)  sweep ~ 31 deg  (fit rms 0.04)
=== section y = -29 (x,z), branch side only
  ring 2 straight  len   7.2  angle    0.0 deg  (-11.1,-2.1) -> (-18.3,-2.1)
  ring 2 straight  len  13.0  angle    0.0 deg  (-18.3,-2.1) -> (-31.3,-2.1)
  ring 2 straight  len   3.5  angle   90.0 deg  (-31.3,-2.1) -> (-31.3,1.4)
  ring 2 straight  len   6.7  angle   90.0 deg  (-31.3,1.4) -> (-31.3,8.1)
  ring 2 straight  len   6.5  angle   49.1 deg  (-30.9,8.9) -> (-26.6,13.8)
  ring 2 straight  len  37.0  angle  180.0 deg  (-23.3,19.0) -> (13.7,19.0)
  ring 2 straight  len   4.8  angle  130.9 deg  (16.6,13.6) -> (19.8,10.0)
  ring 2 straight  len   6.3  angle   90.0 deg  (19.8,8.1) -> (19.8,1.7)
  ring 2 straight  len   3.8  angle   90.0 deg  (19.8,1.7) -> (19.8,-2.1)
  ring 2 straight  len  13.5  angle    0.0 deg  (19.8,-2.1) -> (6.3,-2.1)
  ring 2 straight  len   5.3  angle    0.0 deg  (6.3,-2.1) -> (0.9,-2.1)
  ring 2 arc       radius   0.8  centre (-30.5,8.1)  sweep ~ 70 deg  (fit rms 0.02)
  ring 2 arc       radius  12.0  centre (-35.3,22.2)  sweep ~ 30 deg  (fit rms 0.09)
  ring 2 arc       radius  14.9  centre (28.0,23.3)  sweep ~ 24 deg  (fit rms 0.00)
  ring 2 arc       radius   6.1  centre (-5.1,-1.6)  sweep ~155 deg  (fit rms 0.12)
  ring 3 straight  len   8.0  angle    0.0 deg  (-14.3,-0.1) -> (-22.2,-0.1)
  ring 3 straight  len  14.5  angle   63.4 deg  (-22.0,0.5) -> (-15.5,13.5)
  ring 3 straight  len   8.3  angle  179.9 deg  (-13.8,16.5) -> (-5.6,16.5)
  ring 3 straight  len   4.6  angle   90.0 deg  (-5.6,13.8) -> (-5.6,9.3)
  ring 4 straight  len   4.6  angle   90.0 deg  (-28.5,6.6) -> (-28.5,2.0)
  ring 4 straight  len   2.1  angle   90.0 deg  (-28.5,2.0) -> (-28.5,-0.1)
  ring 4 straight  len   4.9  angle    0.0 deg  (-28.5,-0.1) -> (-23.6,-0.1)
  ring 4 straight  len   4.9  angle   63.4 deg  (-23.0,0.8) -> (-20.8,5.1)
  ring 4 straight  len   9.7  angle   63.4 deg  (-20.8,5.1) -> (-16.4,13.8)
  ring 4 straight  len   5.2  angle  180.0 deg  (-15.1,16.5) -> (-20.3,16.5)
  ring 4 arc       radius  17.8  centre (-37.4,25.4)  sweep ~  6 deg  (fit rms 0.00)
  ring 4 arc       radius  10.9  centre (-33.0,19.7)  sweep ~ 11 deg  (fit rms 0.01)
=== section y = -32 (x,z), branch side only
  ring 0 straight  len   2.0  angle  180.0 deg  (-21.3,-0.7) -> (-23.3,-0.7)
  ring 0 straight  len  13.4  angle   63.4 deg  (-22.9,0.3) -> (-16.9,12.3)
  ring 0 straight  len   2.8  angle    0.0 deg  (-16.9,12.3) -> (-14.1,12.3)
  ring 0 straight  len   4.2  angle    0.0 deg  (-12.1,12.3) -> (-7.9,12.3)
  ring 0 straight  len   2.3  angle    0.0 deg  (-7.9,12.3) -> (-5.6,12.3)
  ring 0 straight  len   4.9  angle    0.0 deg  (-13.1,-0.7) -> (-17.9,-0.7)
  ring 0 straight  len   2.1  angle    0.0 deg  (-19.2,-0.7) -> (-21.3,-0.7)
  ring 0 arc       radius   4.7  centre (-18.7,-1.8)  sweep ~ 13 deg  (fit rms 0.00)
  ring 1 straight  len   2.1  angle    0.0 deg  (-6.6,5.8) -> (-4.5,5.8)
  ring 1 straight  len   3.3  angle   90.0 deg  (0.9,0.6) -> (0.9,-2.7)
  ring 1 straight  len  18.1  angle    0.0 deg  (0.9,-2.7) -> (19.1,-2.7)
  ring 1 straight  len   3.7  angle    0.0 deg  (19.1,-2.7) -> (22.8,-2.7)
  ring 1 straight  len   5.2  angle   90.0 deg  (22.8,-2.7) -> (22.8,2.5)
  ring 1 straight  len   2.8  angle   90.0 deg  (22.8,2.5) -> (22.8,5.4)
  ring 1 straight  len   5.8  angle  130.9 deg  (21.0,10.3) -> (17.2,14.7)
  ring 1 straight  len  39.9  angle    0.0 deg  (14.9,15.9) -> (-24.9,15.9)
  ring 1 straight  len   6.5  angle   49.1 deg  (-26.9,15.2) -> (-31.1,10.3)
  ring 1 straight  len   4.5  angle   90.0 deg  (-34.1,1.8) -> (-34.1,-2.7)
  ring 1 straight  len  22.2  angle    0.0 deg  (-33.2,-2.7) -> (-11.1,-2.7)
  ring 1 straight  len   3.3  angle   90.0 deg  (-11.1,-2.7) -> (-11.1,0.6)
  ring 1 arc       radius   4.8  centre (-4.0,1.0)  sweep ~102 deg  (fit rms 0.02)
  ring 1 arc       radius   4.8  centre (18.0,6.4)  sweep ~ 66 deg  (fit rms 0.05)
  ring 1 arc       radius   1.7  centre (15.5,14.3)  sweep ~100 deg  (fit rms 0.05)
  ring 1 arc       radius   1.4  centre (-25.6,14.6)  sweep ~100 deg  (fit rms 0.05)
  ring 1 arc       radius  12.6  centre (-21.5,2.3)  sweep ~ 42 deg  (fit rms 0.01)
  ring 1 arc       radius   4.9  centre (-6.2,1.0)  sweep ~ 90 deg  (fit rms 0.03)
  ring 3 straight  len   3.1  angle   90.0 deg  (-31.5,2.4) -> (-31.5,-0.7)
  ring 3 straight  len   4.0  angle    0.0 deg  (-29.0,-0.7) -> (-25.0,-0.7)
  ring 3 straight  len   4.5  angle   63.4 deg  (-23.9,0.6) -> (-21.9,4.7)
  ring 3 straight  len   8.5  angle   63.4 deg  (-21.9,4.7) -> (-18.1,12.3)
  ring 3 straight  len   5.9  angle    0.0 deg  (-18.1,12.3) -> (-24.0,12.3)
  ring 3 straight  len   2.7  angle  180.0 deg  (-24.0,12.3) -> (-26.6,12.3)
  ring 3 straight  len   2.8  angle   49.1 deg  (-27.9,10.8) -> (-29.7,8.7)
  ring 3 arc       radius   0.8  centre (-24.7,0.1)  sweep ~180 deg  (fit rms 0.13)
  ring 3 arc       radius   6.3  centre (-25.3,4.2)  sweep ~ 62 deg  (fit rms 0.06)
=== fin thickness and extent (distance between the two cells of the branch, measured along x at mid height z = 9..10)
  y  -21.5  cells 2  at z=9.5: cell A x -18.5..-16.4, cell B x -15.4..-5.5, fin thickness (x) 1.07 -> normal thickness 0.94
  y  -22.5  cells 2  at z=9.5: cell A x -18.5..-16.7, cell B x -15.6..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -23.5  cells 2  at z=9.5: cell A x -23.0..-17.0, cell B x -15.9..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -24.5  cells 2  at z=9.5: cell A x -24.0..-17.3, cell B x -16.1..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -25.5  cells 2  at z=9.5: cell A x -25.0..-17.6, cell B x -16.4..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -26.5  cells 2  at z=9.5: cell A x -26.0..-17.9, cell B x -16.7..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -27.5  cells 2  at z=9.5: cell A x -26.8..-18.2, cell B x -17.0..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -28.5  cells 2  at z=9.5: cell A x -27.3..-18.5, cell B x -17.3..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -29.5  cells 2  at z=9.5: cell A x -27.8..-18.7, cell B x -17.6..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -30.5  cells 2  at z=9.5: cell A x -28.3..-19.0, cell B x -17.9..-5.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -31.5  cells 2  at z=9.5: cell A x -28.8..-19.3, cell B x -18.2..-5.8, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -32.5  cells 2  at z=9.5: cell A x -29.3..-19.6, cell B x -18.5..-6.1, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -33.5  cells 2  at z=9.5: cell A x -29.8..-19.9, cell B x -18.7..-6.6, fin thickness (x) 1.15 -> normal thickness 1.02
  y  -34.5  cells 1
  y  -35.5  cells 1
=== long section x = -12.4 (columns are y,z; angle is from +y)
  ring 0 straight  len  10.7  angle   11.2 deg  (-28.0,-1.9) -> (-38.5,-4.0)
  ring 0 straight  len   2.1  angle   56.6 deg  (-38.3,6.4) -> (-37.1,8.1)
  ring 0 straight  len   5.6  angle   56.6 deg  (-34.8,11.6) -> (-31.8,16.3)
  ring 0 straight  len   2.1  angle    0.0 deg  (-23.4,20.8) -> (-21.3,20.8)
  ring 0 straight  len   3.9  angle  150.0 deg  (-22.6,15.9) -> (-26.0,17.9)
  ring 0 straight  len  11.5  angle  149.9 deg  (-35.9,6.3) -> (-26.0,0.5)
  ring 0 arc       radius   3.7  centre (-38.2,-0.2)  sweep ~117 deg  (fit rms 0.04)
  ring 0 arc       radius  10.0  centre (-23.4,10.7)  sweep ~ 57 deg  (fit rms 0.00)
  ring 0 arc       radius   6.2  centre (-24.8,12.0)  sweep ~ 59 deg  (fit rms 0.09)
  ring 1 straight  len   5.4  angle   90.0 deg  (16.1,13.0) -> (16.1,18.4)
  ring 1 straight  len   2.4  angle   90.0 deg  (16.1,18.4) -> (16.1,20.8)
  ring 1 straight  len   3.8  angle  180.0 deg  (17.2,20.8) -> (21.0,20.8)
  ring 1 straight  len   4.3  angle   90.0 deg  (21.7,20.8) -> (21.7,16.4)
  ring 1 straight  len   3.4  angle   90.0 deg  (21.7,16.4) -> (21.7,13.0)
```

## branch_stations.csv (air cells with x_local < -5.1; columns: y, number of cells, total air area mm2, area-weighted centroid x and z, x min/max, z min/max of the cells)
```
y,n_cells,air_area_mm2,centroid_x,centroid_z,x_min,x_max,z_min,z_max
-21.5,2,197.5,-11.8,10.2,-18.5,-5.5,2.0,18.6
-22.0,2,194.6,-11.8,10.3,-18.5,-5.6,2.1,18.6
-22.5,2,196.9,-11.9,10.2,-18.5,-5.6,1.7,18.6
-23.0,2,263.2,-13.9,10.0,-22.5,-5.6,1.1,18.8
-23.5,2,268.8,-14.2,10.0,-23.0,-5.6,1.0,18.7
-24.0,2,273.8,-14.4,9.9,-23.5,-5.6,0.9,18.7
-24.5,2,278.3,-14.6,9.8,-24.0,-5.6,0.8,18.7
-25.0,2,282.3,-14.9,9.8,-24.5,-5.6,0.7,18.6
-25.5,2,285.7,-15.1,9.7,-25.0,-5.6,0.6,18.5
-26.0,2,288.7,-15.4,9.5,-25.5,-5.6,0.5,18.3
-26.5,2,291.1,-15.6,9.4,-26.0,-5.6,0.4,18.1
-27.0,2,292.9,-15.9,9.2,-26.5,-5.6,0.3,17.9
-27.5,2,294.1,-16.2,9.1,-27.0,-5.6,0.2,17.6
-28.0,2,294.6,-16.5,8.9,-27.5,-5.6,0.1,17.3
-28.5,2,294.2,-16.9,8.7,-28.0,-5.6,0.0,16.9
-29.0,2,292.6,-17.2,8.4,-28.5,-5.6,-0.1,16.5
-29.5,2,289.5,-17.6,8.1,-29.0,-5.6,-0.2,15.9
-30.0,2,284.3,-18.0,7.8,-29.5,-5.6,-0.3,15.3
-30.5,2,277.0,-18.5,7.4,-30.0,-5.6,-0.4,14.5
-31.0,2,268.6,-19.0,7.0,-30.5,-5.6,-0.5,13.8
-31.5,2,259.3,-19.5,6.6,-31.0,-5.6,-0.6,13.0
-32.0,2,248.9,-20.0,6.1,-31.5,-5.6,-0.7,12.3
-32.5,2,237.2,-20.5,5.6,-32.0,-5.6,-0.8,11.5
-33.0,2,222.2,-21.0,5.2,-32.1,-5.7,-0.9,10.8
-33.5,2,206.3,-21.5,4.7,-32.1,-6.1,-1.0,10.0
-34.0,2,190.4,-21.9,4.2,-32.1,-7.8,-1.1,9.2
-34.5,1,85.7,-27.3,4.0,-32.1,-20.7,-1.2,8.5
-35.0,1,77.9,-27.6,3.5,-32.1,-21.2,-1.3,7.7
-35.5,1,70.2,-27.8,3.1,-32.1,-21.7,-1.4,7.0
-36.0,1,62.7,-27.9,2.6,-32.1,-22.3,-1.5,6.2
-36.5,1,55.6,-28.1,2.1,-32.1,-22.8,-1.6,5.5
-37.0,1,48.8,-28.2,1.6,-32.1,-23.3,-1.7,4.7
-37.5,1,42.6,-28.3,1.2,-32.1,-23.8,-1.8,3.9
-38.0,1,36.9,-28.4,0.7,-32.1,-24.3,-1.9,3.2
-38.5,1,31.5,-28.5,0.3,-32.1,-24.5,-2.0,2.4
-39.0,1,30.7,-28.5,0.2,-32.1,-24.5,-2.1,2.3
-39.5,1,31.5,-28.6,0.2,-32.1,-24.6,-2.2,2.3
-40.0,1,34.9,-28.6,0.3,-32.1,-24.6,-2.3,2.8
```
