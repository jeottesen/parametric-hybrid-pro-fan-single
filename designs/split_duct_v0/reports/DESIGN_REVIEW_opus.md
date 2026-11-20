---
status: current
date: 2026-11-08
scope: architecture and code review before the split duct, with a status table of its recommendations
designs: 
data: 
supersedes: 
superseded_by: 
---
# Design and code review: single-duct groundwork before the split duct (2026-11-08)

> **Status of the recommendations (2026-11-08, added by the owner's session; the review text below is unchanged).** Its 12 items of work: 1 stage invariants - done (`duct/geom/invariants.py`); 2 sim sanity checks and re-tagging the old trials - done (`post_v2.py`, `TRIALS_VALIDITY.md`); 3 content-hash ids, per-design directories, stage JSON - done (`geom/paths.py`, `manifest.py`; stage JSON from the sim scripts beyond `post_v2` open); 4 typed spec - done (`geom/spec.py`); 5 path layer - done (curve-level lift, yaw-limited frames, arc-length stations for bezier3d); 6 footprint flange - done as `flange.ears` (the 45 degree gusset was measured and rejected: `FLANGE_AUDIT.md`); 7 direct mesher - done (`geom/mesher.py`, `triangle` library); 8 3D wall check - done; 9 exit placement from clearance - done (`exit.place`); 10 two-jet metrics - done (ring, front coverage; per-arm flow split waits for arms); 11 search fixes - done and extended (warm start, option B objectives); 12 archive legacy - done as `duct/LEGACY.md` (nothing moved). Section F (split-duct readiness) is the remaining work list: issue #17 (the old handoff's N4).

Scope: `duct/base_v2_cq.py` and its pipeline (`check_v2`, `build_stock_like`, `check_duct`, `overhang_check`, `quick_v2.sh`, `search_v2`, `score_v2`, `sim/post_v2.py`, `build_fluid_stl.py`), the parameter files and the result write-ups. Review only: no existing file was changed, no sim or search was run. All numbers below were measured on the existing artifacts in `duct/out/` (the parts and meshes the last batches used) with small scripts in `$TMPDIR/rev/` (voxel distance maps, winding numbers, per-station sections). The key algorithms are sketched in the text, so the report stands on its own if `$TMPDIR` is cleared.

Severity: **blocker** = gives wrong results now or will break the split duct; **high** = will cost sims or a reprint; **medium** = friction or fragility; **low** = cleanup.

---

## Executive summary: what I found and the top 5 actions

The errors you listed are not separate bugs. They come from one gap: **no stage checks that its geometry is valid before passing it on.** Every stage trusts the previous one, and validity is judged on logged numbers (signed volume, "watertight", body count) that a broken solid can still pass. Three findings stand out:

1. **Every `bezier3d` duct is a self-intersecting solid** (blocker). The outer loft folds back on itself where the 43 mm wide flange is swept along a path that turns sideways near the entry. Up to 2.8 mm of the flange edge then lies upstream of the previous station. The result is a region turned inside-out (winding number -1), measured with an exact generalised-winding-number test: **304 mm³ in c20x's outer, 292 mm³ in the duct mesh, 281 mm³ in the print/CFD mesh**; also b3d control 243, a20 331, c15 289, a10t 269, r10 273 mm³. Legacy-mode designs (d0, w55) are clean. Effects:
   - OpenCascade's `isValid()`, manifold3d's `status()` and trimesh's `is_watertight` all report OK, so nothing caught it.
   - **589 of c20x's 963 mm² of "outside overhang" sits behind the entry plane, inside the base region (the base alone has 0).** The overhang objective of every bezier3d design is mostly this artifact.
   - The duct-to-base overlap is negative (-3.5 mm³, -4.2 mm³).
   - Manifold booleans on self-intersecting input have no defined result. This is the likely root cause of the sliver and fragment incidents (#3 and #4a).
2. **Half of the original 60-trial search ran without the duct** (blocker evidence, historical). In `duct/out/n*_fluid.log` and `o*_fluid.log`, **32 of 62 trials have a duct volume in the fluid domain that differs from the fused part by more than 2 %**. Examples: n1 2 mm³, n43 6, n9 20, n57 45 against about 10,500. 18 of those 56 completed trials show the unloaded-fan signature (Q 1.36 to 1.42 L/s at 21 to 26 Pa). The d0 to d4 trials themselves were valid. But the TPE model, the Pareto front and the "near-zero airflow designs seen 6 times" note in DESIGN.md all come from corrupted evaluations. The current volume guard in `quick_v2.sh` is now a tautology: it compares the npz mesh with itself.
3. **The only dead plastic is the flange block, and it is significant.** Beyond about 8 mm downstream of the entry, every design has **0 mm³** of material in regions thicker than 3 mm. Within the flange zone:
   - d0 has **1,152 mm³ of duct material in regions at least 3 mm thick** (25 % of the duct, 11 % of the print), 703 mm³ of it more than 3 mm from any passage. w55 has 1,378 mm³.
   - The flange zone also produces **248 of d0's 376 mm² of outside overhang**.
   - Despite the docs ("flange over the base lugs"), only **36 mm² (d0) or 20 mm² (c20x) of the flange face sits on base material**; 92 % of it has no base under it.
   - Deleting the flange saves 996 mm³ but removes the bond and adds overhang. The fix is a flange built from the base contact footprint, not deletion.

Also found:
- The legacy sweep shears sections up to 58° (d0) and 71° (w55). The true 3D side walls drop to about 1.0 mm where `check_v2` reports 1.2 to 2.0 mm.
- The z lift adds a 30 to 68° kink in bezier3d paths (c20x, r6, r10).
- `search_v2.py full` as written **would never run a sim**: PASSAGE_TOL defaults to 0 at 45°, and no design is below 188 mm². Its space also **cannot represent c20x** (no bezier3d, no aim).

**Top 5 actions (do these before writing any split-duct code):**

| # | Action | Effort |
|---|---|---|
| 1 | **Add invariants at every boundary, and fail if they break**: a fold predictor before lofting, signed volume equal to occupied volume after meshing, a minimum base contact, a check on the final fluid geometry instead of the npz-vs-itself guard, and a sanity check on the sim result (unloaded fan, Q outside 0.5 to 1.2 L/s). | S |
| 2 | **Rebuild the path and frame layer**: build frames from the *final* curve (with the lift and ramp inside the curve, not added afterwards), stations spaced by arc length with dedupe, and a flange that does not rotate with the path frame. | M |
| 3 | **Replace the flange slab with a footprint flange** (bond pads plus transitions of at least 45° in the print frame). Add a thick-material check and a mass proxy to the score. | M |
| 4 | **Fix the search before running it**: a passage criterion that can be met, a bezier3d + aim space, the exit offset derived from clearance, no inert dimensions, a new seed per chunk, normalised constraints, rejects recorded as infeasible, 3 objectives instead of 5. Also verify 0.036 s against 0.06 s on 4 designs. | M |
| 5 | **Typed spec, content-hash design IDs and a JSON manifest per stage**, driven from Python. Only then generalise to N branches (trunk + arms). | M to L |

---

## Filled-plastic audit (section B, measured)

**Method.**
- **Voxelisation:** the one-piece print part, the base and the air solid, at 0.2 mm, by even-odd fill of manifold3d z-slices.
- **Distance map:** a Euclidean distance transform of the solid.
- **Thick material:** the morphological opening of the solid by a ball of radius r (material inside regions at least 2r thick). Nominal 2 mm walls, including their mitred corners (inscribed radius at most 1.17 mm), do not count at r = 1.25.
- **Far from passage:** duct-only voxels (fused minus base) farther than d from the air-solid surface.
- **Location:** binned by distance downstream of the entry plane (entry frame at t = 0).
- **Folds:** a winding-number grid built from raw triangles; GWN spot checks confirm winding -1.
- **True wall:** distance from samples on the passage surface to the outer surface.

| | d0 (legacy) | w55 (legacy) | c20x (bezier3d) | c20x_r6 | c20x_r10 |
|---|---|---|---|---|---|
| fixed base (mm³) | 5,894 | 5,894 | 5,894 | 5,894 | 5,894 |
| duct, signed volume (mm³) | 4,643 | 4,451 | 4,341 | 4,233 | 4,147 |
| duct material in regions ≥2.5 / ≥3 / ≥4 mm thick | 1,299 / **1,152** / 743 | 1,864 / **1,378** / 780 | 816 / **682** / 421 (+x half corrupted, see fold) | 809 / 684 / 433 | 808 / 683 / 433 |
| of the ≥3 mm material: -side (+x) / +side (-x) | 865 / 286 | 919 / 458 | **0** / 682 | 0 / 684 | 0 / 683 |
| downstream position of the ≥3 mm material (bins -1–2 / 2–4 / 4–6 / 6–8 / 8–10 / >10 mm) | 565 / 397 / 154 / 34 / 1 / **0** | 767 / 504 / 107 / 0 / 0 / **0** | 183 / 204 / 155 / 92 / 44 / 4 | 184 / 203 / 156 / 92 / 46 / 3 | same as r6 |
| duct material >2.5 / >3 / >4 mm from the passage | 812 / **703** / 522 | 977 / **836** / 610 | 326 / 212 / 55 | 326 / 213 / 56 | 326 / 213 / 55 |
| 2D ring excess in the flange zone (∫(ring − perimeter × wall) ds) | 963 | 1,043 | 944 | 944 | 944 |
| ring excess beyond the flange zone | 0 | 1 | 0 | 0 | 0 |
| **inverted fold (winding -1) in outer / print mesh** | 0 / 0 | 0 / 0 | **304 / 281** | 291 / – | 284 / 273 |
| duct ∩ base overlap (mm³) | 10.9 | 10.8 | **-3.5** | **-4.2** | 0.7 |
| flange face resting on base material (interface plane) | 36 of 459 mm² | – | 20 of 246 mm² | – | – |
| outside overhang at 45°: total / flange zone / behind the entry plane | 376 / 248 / 0 | 274 / 176 / 0 | **963 / 263 / 589** | 912 (total) | 924 (total) |
| passage wall thinner than 1.0 mm in 3D (share of passage-wall samples, t 0.2–0.97) | 3.5 % (none under 0.5 mm; -x side wall, upper half, t 0.2–0.6, where the legacy shear is largest) | 4.3 % | 3.8 % (1.4 % < 0.5 mm) | – | **8.6 %** (0.5th percentile 0.05 mm) |
| `check_v2` reported min wall | 1.20 | 1.38 | 1.20 | 1.20 | 1.20 |

For context, the fixed base itself has 4,689 mm³ (80 %) in regions at least 3 mm thick and a maximum inscribed radius of 4.0 mm. That is the stock ring plate and is not ours to change.

**Where the dead material is and whether it is needed.**
- **The flange slab** (`flange.side_lo/side_hi/u_lo/u_hi` = -25.15/17.95/-10.7/10.6 around a 27.3 x 16.8 passage) leaves an 11.5 mm thick side wall on the +x side and about 4.3 mm on the -x side at the entry. `section_pts` blends it into the tight outline over t = 0.04 to 0.18 (about 5 mm of path; `base_v2_cq.py:171-193`). That is 1,150 to 1,380 mm³ of solid in the legacy designs, about 10 % of the print mass.
- **What the slab is for:**
  - Bonding to the base: only 36 mm² of it lands on base material at the interface plane (the base cross-section there is 94 mm², a strip at u 2.8..10.6).
  - Stiffness at the root: a real but unquantified need.
  - A step from the base outline to the duct: this step is where 2/3 of d0's outside overhang comes from.
  - It does not seal against the fan: the fan housing was never in the clash check (see G).
- **In-memory variants of d0** (built in `$TMPDIR`, same pipeline):

  | variant | duct (mm³) | change | base overlap (mm³) | outside overhang at 45° (mm²) |
  |---|---|---|---|---|
  | as built | 4,643 | – | 10.9 | 376 |
  | no flange | 3,647 | **-996** | 0.1 (bond lost) | 406 |
  | `flange.end` 0.08 | 4,068 | -575 | 10.9 | 420 |

  So about 600 to 1,000 mm³ (0.8 to 1.3 g PETG of 12.3 g) is removable. It has to be done with a flange **shaped by the base contact**, not by shortening the blend, or the bond and the overhang get worse.
- **Beyond the flange zone the "outer = passage + wall" construction is clean**: 0 mm³ of thick material everywhere. The roof rise, floor lip, aim and floor ramp do **not** create solid blocks. Their problem is the opposite: walls that are too thin (shear) and folds (below).

**(1) Parametric fix.**
- Build the flange in the **entry frame as fixed geometry**, not as a station outline swept by the path frame.
  - Outline = union of (passage ⊕ wall) and *bond pads* = (base cross-section at the interface ∩ a band, typically within 3 to 4 mm of the passage).
  - Transition: loft (or `manifold.hull` per pad) from that outline to the tight outline at t_end. Choose t_end per pad so that the pad's underside slopes at least 45° in the print frame. Compute this from `UP` (already in `base_v2_cq.py:26`), not from a fixed t.
  - Optional: pocket anything farther than wall + 0.5 mm from both passage and base contact. Never pocket into closed voids.
- Remove `flange.side_lo/side_hi/u_lo/u_hi` from the parameter set (they are not design freedoms; they come from the base). Expose only `flange.pad_margin` and `flange.min_bond_mm2`.

**(2) A check so it cannot come back** (add to `check_v2`; numbers from this audit).
- Cheap, about 1 s, CAD stage: `excess_ring_mm3 = Σ (A_outer − A_air − perimeter_air × wall) Δs`, summed over arc-length stations with Δs ≤ 1 mm. Fail above about 150 mm³ (d0 963 today; a footprint flange should land near 100 to 200, so set the limit from the first footprint build).
- Mesh stage, about 20 s at 0.2 mm, or 3 s at 0.4 mm: `thick_duct_mm3` = duct-only volume of the opening by r = 1.5 mm (excluding base voxels). Fail above about 200 mm³ (d0 1,152, w55 1,378). Also report `far3_mm3` (duct material more than 3 mm from the passage).
- **Score:** add `duct_volume_mm3` (or `mass_g = 1.27e-3 × V_duct`) as a minimised objective, or as a soft term in `net_score` (for example `net -= 0.1 × (V_duct − 4,000)/1,000`). Keep `thick_duct_mm3` a constraint, not an objective. The objective would just reward thin walls.

---

## A. Architecture: builder and pipeline for a second (split) branch

### A1. Single-duct assumptions in `base_v2_cq.py` that will hurt (blocker or high)

| where | assumption | why it hurts the split duct |
|---|---|---|
| `frame_at` L78-97 | One function does three jobs. (1) It evaluates the path (two different path models, legacy and bezier3d). (2) It builds the frame (world-down projection; roll). (3) It **moves the centre afterwards** with the z lift (L94-96) and floor ramp (L92-93), while keeping the frame of the *unlifted* curve. | The section planes no longer match the true path tangent. Measured worst angle between the section normal and the true tangent: c20x **32°** (a jump from 0° at t 0.25 to 31° at t 0.30, where the lift starts), r6 **54°**, r10 **68°**. The r10 centreline is not even monotonic in z (11.38, then 10.99, then 11.28 mm at t 0.15 / 0.20 / 0.25). The walls shear thin, and on the inside of the kink the loft can fold. Arms that dive toward the bed near the nozzle will engage the lift hard. |
| legacy path L81-85 | `n = (0, dy, dz)` drops the x part of the tangent, so sections are sheared, not perpendicular. | Max shear 58° (d0) and 71° (w55). True 3D side walls drop to about 1.0 mm while the 2D check reports 1.2 to 2.0. Legacy cannot be the arm model, and the "d0 within 2 %" golden test validates a sheared sweep. |
| bezier3d frame `_frames3d` L69-77 | u = world-down projected into the section plane; raises if the path comes within about 17° of vertical (L76). | The owner's end state is "arms that point straight at the bed": that is a vertical tangent, so the frame is undefined there. It needs a fallback (a rotation-minimising frame with a roof reference). |
| flange in `section_pts` L171-193 | The flange is a *section outline*, so it is swept with the path frame. | The cause of the bezier3d fold (below). A trunk + arms builder will sweep it even further. |
| `hexagon` L127-131, `walls_at` L38-45 | The roof is always on -u. The +u wall is the "floor" only near the exit; at the entry +u is the back wall, and `floor_wall` thins the +u wall along the **whole** path via `smooth(t)` (mid-path 1.6 mm). This contradicts BASE_V2_PARAMS ("floor lip at the exit"). | For mirrored arms the roof side relative to print-up must be per arm (print-up has x = 0, so mirroring about x = 0 keeps it, but an arm turning toward ±x changes which side is "up"). The roof direction check is only a WARNING (L229-230). |
| module state L21-24 (`_FP`), L57-58 (`_cache`) | Global caches keyed by an md5 of the *whole* P. | Per-arm sub-specs need per-object caches. Any mutation between calls in one process (search, variants) silently hits the old cache unless the hash covers everything. Put the cache on the Path object instead. |
| `prm` L29-35 plus defaults in `walls_at` L40, `size_at` L47, `rise_profile` L114 (taper 0.35), `radii_for` L162 (0.8 for gable), `section_pts` L169-170 (`section.n`), `build` L200 (`overlap`, `stations`) | Defaults live in at least 7 places. Unknown keys are ignored; mode-dependent keys are silently ignored (`path.aim` and `path.waypoint` do nothing in legacy mode, L82). | A typo or a misplaced key produces a different design with no error. That is incident #5 in a different form. |
| `build` L200 | The station set = uniform t ∪ flange stations; **near-duplicates survive**: t = 0.18 (flange end) and 2/11 = 0.1818 are 0.05 mm apart in every 12-station design. | Gives a 0.05 mm thick ruled loft segment, which tessellates into degenerate triangles: 103 zero-area triangles in c20x's outer, minimum area 9e-8 mm². |
| `build` L211-217 splitter | Fins are 4-point boxes at ±h/2 + 0.5 in the unlifted, un-roofed frame. | They ignore the roof rise, lip and superellipse. A splitter in the split duct must be the *gap between two air solids*, not a fin. |
| `__main__` L228 | The output directory is `P["name"]`. The pipeline addresses everything by file name. | Incident #5. |

### A2. Target data model (sketch)

```python
# duct/geom/spec.py  -- ONE place for defaults, validation and identity
@dataclass(frozen=True)
class SectionSpec:  shape: Literal["rect", "superellipse"] = "rect"; n: float = 8.0; r_corner: float = 0.0
@dataclass(frozen=True)
class WallSpec:     side: float = 2.0; roof: float = 2.0; floor: float = 2.0; floor_exit: float = 1.2; lip_r: float = 0.0
@dataclass(frozen=True)
class ExitSpec:     clearance_gap: float = 4.0       # mm to the heater block: the builder SOLVES the position
                    aim_elev: float = 0.0; aim_az: float = 0.0; w: float = 16.6; h: float = 4.5; lip_bottom_z: float = 0.6
@dataclass(frozen=True)
class BranchSpec:   exit: ExitSpec; lead_in: float; lead_out: float; waypoint: tuple[float, float, float] | None = None
                    shrink_start: float = 0.12; shrink_exp: float = 1.0; section: SectionSpec = SectionSpec()
@dataclass(frozen=True)
class DuctSpec:     schema: int = 3; trunk: BranchSpec | None = None; arms: tuple[BranchSpec, ...] = ()
                    split_s: float | None = None; splitter_t: float = 1.5; symmetric: bool = True
                    walls: WallSpec = WallSpec(); flange: FlangeSpec = FlangeSpec(); z_floor_min: float = 0.6
    def validate(self) -> list[Reason]: ...          # machine-readable reasons, no silent ignores
    def id(self) -> str: return sha1(canonical_json(self))[:10]   # content id; 'name' is a label only
```

```python
# duct/geom/path.py -- a Path OWNS its frames; any lift lives in the curve, never in a station shift
class Path:
    def __init__(self, ctrl, roof_ref=UP_PRINT, z_min_fn=None): ...  # z_min_fn(s) -> clearance-aware floor
    def at(self, s) -> Frame: ...          # s = arc length; Frame(c, n, side, u) with n = TRUE tangent
    def stations(self, ds_max=1.0, extra=()) -> np.ndarray: ...       # arc-length spacing + dedupe (tol 0.2 mm)
    def min_bend_radius(self) -> float; def fold_margin(self, outline_extent) -> float
```

```python
# duct/geom/build.py -- one entry point, returns geometry + a report, raises SpecError with a code
def build(spec: DuctSpec) -> Built:            # Built(air: Mesh, outer: Mesh, duct: Mesh, print_: Mesh, report: dict)
    paths = make_paths(spec)                    # trunk + arms (mirrored at SPEC level, then orientation fixed)
    for p in paths: assert_no_fold(p, outline_fn)            # see C2
    air   = union(loft_mesh(p, air_outline)   for p in paths)  # direct ruled mesh or OCC loft, same kernel throughout
    outer = union(loft_mesh(p, outer_outline) for p in paths) + flange_from_base(spec, BASE)
    duct  = outer - air;  print_ = BASE + duct
    return Built(..., report=invariants(air, outer, duct, print_))   # volumes, occupied vs signed, contact, thick, walls
```

### A3. Refactor sequence (cheap and testable, ordered by risk removed)

1. **Invariants first** (C2, E1) around the current code: a fold predictor, occupied vs signed volume, contact area, a final-geometry check and a sim sanity check. Nothing else changes, and it immediately flags all bezier3d designs. S.
2. **Design identity and manifests**: content-hash ID, `out/<id>/manifest.json` per stage, JSON outputs from `check_v2`, `check_duct`, `build_stock_like`, `overhang_check` and `post_v2`. The shell scripts read JSON with `jq` (or `python -c`) instead of `grep | awk`. S to M.
3. **Spec dataclasses** loaded from the existing JSON, with all defaults in one place and unknown or mode-invalid keys rejected. Keep the JSON layout; add `schema`. S.
4. **Path object**: true-tangent frames, arc-length stations, the lift moved *into* the curve (lift the control polygon, or add `z_floor_min` as a penalty or reject; see D2), and the rotation-minimising fallback near vertical. Golden test: v2_d0_b3d air volume within 0.5 % of today, no folds. M.
5. **Footprint flange** (B). M.
6. **Wall offset from the true 3D geometry** (check the 3D wall on the mesh; keep the per-edge 2D offset). S.
7. **N branches**: trunk + arms on the same Path and Section code; spec-level mirroring; air union, then subtraction. L.

**What not to refactor yet:**
- The OpenLB case and `postprocess.py`. Only add sanity checks and generalise the aim metric.
- The slicer tooling.
- `pro_like_cq.py` and `stock_like_cq.py`: freeze them as references, do not port them, delete the copies (G).
- Roof styles: park them; they lost in the geometry search and the split halves the spans.
- A B-rep STEP of the fused part: the base is an STL; a duct-only STEP for finalists is enough.

---

## B. Filled-in plastic

See the audit section above for numbers, the fix and the check.

**Severity: high.** Not because of the gram or two, but because the same flange step produces 2/3 of the outside overhang, and the flange is what folds in bezier3d.

---

## C. Resilience of the geometry pipeline

### C1. Measured defects (blocker)

- **Self-intersecting bezier3d outer lofts.** Measured volumes are in the summary; affected: b3d control, a20, c15, a10t, c20x, r6, r10.
  - Mechanism: the frames are perpendicular to the true tangent. Near the entry the 3D cubic picks up x velocity, so successive section planes **yaw**. The flange outline reaches 25 mm out to the +x side of the centre, so a yaw of only 0.06 rad moves its far edge back further than the centre advances.
  - Station-advance test, (p_{k+1} − p_k) · n̄ per outline vertex: worst vertex -1.97 / -2.30 / -2.45 mm on c20x stations 0→0.04→0.09→0.18 (a20: -2.83). The air passage folds too: -1.48 mm at the entry, and **-1.09 mm at t 0.91→1.0 on r10** (the aimed mouth).
  - Legacy has no yaw (all planes contain the x axis), so d0 and w55 do not fold at the flange. w55 does show -0.45 mm at t 0.36→0.46, close to the edge.
- **No layer detects it.**
  - OCC `isValid()` checks topology, not global self-intersection.
  - manifold3d `status()` checks manifoldness; booleans on self-intersecting input are documented as undefined.
  - trimesh `is_watertight` is a topology test only.
  - The signed volume looks plausible because the inverted region subtracts.
  - The fused body count stays 1.
- **Downstream symptoms:**
  - Negative duct ∩ base volumes (-3.5, -4.2 mm³).
  - The 589 mm² overhang artifact.
  - `drop_slivers` (`build_stock_like.py:18`) keeps components with `volume() >= 1`, so it silently drops **negative**-volume components of any size.
  - `save()` (L21-25) and `build_fluid_stl.py:16-17` keep "the largest component by face count". That is fine for fragments, and silent data loss for a real second body: a detached arm or splitter in the split duct would be discarded without a message.
- **The current lost-duct guard is a tautology.** In the npz path, `build_fluid_stl.py` prints the volume of the npz manifold and `quick_v2.sh:25` compares it with the volume of the same mesh from the bool log. It only catches the old STL fallback. The solid that OpenLB actually sees (the union `solid`, L63, then OpenLB's voxelisation, then `SOLID_FROM_VTK`) is never checked.

### C2. Recommended pipeline

**Option 1 (recommended for the search loop): mesh the ruled lofts directly.** The lofts are ruled already (`makeLoft(ws, True)`). With identical vertex counts per station, the mesh is a set of triangle strips between consecutive outlines plus two caps: about 30 lines of numpy. It is exactly the same geometry as the OCC ruled loft, takes milliseconds, has no tessellation tolerance, no zero-area triangles, no STL, and a guaranteed-manifold topology. Then use manifold3d for `outer − air`, the arm unions and the fuse with the base STL, and save `npz` only. **Never write and re-read an STL inside the pipeline.** STL is an export artifact for Orca and humans. Use CadQuery only to export a duct-only STEP for finalists, from the same station outlines, with a test that its volume matches the mesh within 0.2 %.

**Option 2: stay in OCC for all duct booleans** (`outer.cut(air)`, unions, splitter) and tessellate once at the end. This gives a STEP deliverable for free, but OCC lofts plus booleans are slower, and OCC's own tessellation produces the slivers seen here. Option 1 is simpler, faster and easier to test; manifold3d is already the kernel for the fuse and the fluid domain.

**In both cases, the invariants must hold on the meshes passed between stages.** Put them in one module `duct/geom/invariants.py`; each stage writes them into its manifest and **raises** on failure.

| boundary | invariant (fail = stop with a reason code) |
|---|---|
| before the loft | Fold predictor: for each consecutive station pair and each outline vertex, (p_{k+1} − p_k) · n̄ ≥ 0.05 mm, for air and outer. Also min bend radius ≥ 0.6 × the section's half extent in the bend plane (DESIGN.md asked for this; it is not implemented). |
| after meshing outer and air | occupied volume (even-odd raster or GWN on a 0.4 mm grid) = signed volume within 0.5 %; 1 component; no triangle with area below 1e-6 mm². |
| duct = outer − air | V(duct) = V(outer) − V(air ∩ outer) within 0.5 %; components = 1 + number of intended separate parts (0); every dropped component has \|V\| < 0.1 mm³ (log the signed V). |
| fuse with the base | V(print) = V(base) + V(duct) − V(base ∩ duct) within 0.2 %; V(base ∩ duct) ≥ the minimum bond (for example ≥ 5 mm³, contact area ≥ 30 mm², tune from the footprint flange); components = 1. |
| fluid domain | Do not compare the duct with itself. Rasterise the final `solid` manifold at dx and count solid cells inside the duct's bounding box; compare with the expected `(V(print) + V(other solids in the box)) / dx³` within 3 %. After the sim, check the same against `SOLID_FROM_VTK`. |
| sim result | Q in [0.5, 1.2] L/s and dP in [35, 80] Pa for any duct of this family. **Q > 1.3 or dP < 30 marks the run INVALID** (the unloaded-fan signature that marked 18 of the 56 completed trials in the old search). The band must contain at least N cells, and no sector may be NaN. |

### C3. Loft failure modes you have not hit yet (medium to high)

- **The flange blend silently disappears** if the outline vertex counts differ: `if len(F) == len(O)` (`base_v2_cq.py:193`) has no else branch. Any new section type (for example a D-shaped half-section for the arms) will lose its flange without a message.
- **Duplicate points:** `round_poly` clamps tangent lengths to 45 % of the shorter edge, and `dmin` is 0.3 (L151-152). On short edges (flat_top 1 mm, narrow mouths) the arc end points coincide. OCC `makePolygon` may merge points within its tolerance, which changes the vertex count, and the ruled loft then pairs the wrong vertices (twist) or fails.
- **`offset_poly`** (L132-143) decides "outward" from the centroid and has no mitre limit. Acute vertices (gable apex, the cusp between two arms at a splitter) produce spikes. Non-convex outlines (a kidney-shaped section wrapping the nozzle) get inward normals.
- **The superellipse outer is the same superellipse in a larger box** (L177), not an offset. For n = 3 the wall varies (2.28 nominal, 2.56 to 2.61 maximum in w55); for n near 2 with an aspect ratio of 4 it is worse.
- **The exit lip flare** (L204-209) grows the air by `lip_r` on all sides at the mouth face, so the mouth wall is `wall − lip_r` and the floor lip is `floor_wall − lip_r`. Measured on w55: 1.09 mm, where `check_v2` reports 1.38. The search allows `lip_r` 1.0 with `floor_wall` 1.2, which leaves a 0.2 mm knife edge. `check_v2` also ignores the lip in the exit area.
- **Stations are uniform in t, not arc length.** 12 stations over 29 to 31 mm means about 2.6 mm spacing, too coarse for the arms' tight bends (chord error, fold risk). `smooth_loft` (B-spline) can overshoot between stations, where nothing is checked.
- **`check_v2` checks 41 planar sections in 2D only.** Neither the 3D wall nor anything between stations is checked. That is why the legacy shear and the aimed-mouth thinning were never seen.

---

## D. Parameterisation and the optimiser

### D1. Blockers in `search_v2.py` as it stands

- **The full stage never simulates.** `score_v2.PASSAGE_TOL` defaults to 0 (`score_v2.py:9`) and the gate is `passage_mm2 > PASSAGE_TOL` at 45° (`search_v2.py:53`). Every design measured so far is at 188 mm² or more (bezier3d family 293 to 426 mm²). So every trial is "not simulated" and gets worst-case objectives. GEOMETRY_SEARCH.md recommends a graded 30° constraint (≤ 150 mm²); the code was not changed to match.
- **The space cannot represent the current best design.** BASE is `v2_d0_flat` (legacy), and SPACE (L13-14) has no `mode`, `aim`, `floor_ramp` or `waypoint`. COMBINED_BATCH.md's "what to put in the full search" is not implemented.
- **Chunk restarts replay the random start-up trials.** `TPESampler(seed=7)` is rebuilt in every chunk with `load_if_exists`. Verified with Optuna 5.0: a two-chunk run with 3 trials each proposed x = [0.0763, 0.4384, 0.978, 0.0763, 0.4384, 0.978]. With 15-minute trials and 100-minute chunks, the 20 start-up trials span about 4 chunks, so roughly 15 of them would be repeated sims. Fix: `seed = 7 + len(study.trials)`, or `sampler.reseed_rng()`.

### D2. Coupled, inert and discontinuous parameters (high)

- **exit_y vs aim vs clearance.** Measured: about +1.5 mm per 10° of aim keeps the 3 mm gap (AIM_BATCH and COMBINED_BATCH). Do not search `exit_y`. Search `clearance_gap ∈ [3.2, 8]` and have the builder place the mouth: move the exit centre along -n_aim (or along +y) until the min distance from the mouth's outer outline (and the next 5 mm of duct) to the heater-block mesh equals the gap. That is a 1D root find of a KD-tree query, about 10 ms. The clearance constraint then holds by construction and its cliff disappears. Keep `check_duct` as the verifier.
- **exit_z_bottom vs aim vs lift.** `z_center = z_bottom + h/2` (L19) is wrong for an aimed section: the lowest outer point is the floor-lip corner rotated by `elev`. Define `lip_bottom_z` (the lowest outer point at the mouth) and solve `z_center` from the section geometry. Then the lift never engages at the mouth.
- **The lift and floor_ramp are repairs on top of repairs.** The lift pins the floor at 0.6 mm for about 20 mm (#8), and floor_ramp patches that. **Measured side effects:** the ramp adds the 54° and 68° kinks and raises the passage overhang at 45° from 331 (c20x) to 389 (r6) and 426 mm² (r10). Neither result is in the write-ups. Recommendation: make `z_floor_min(s)` a constraint on the *curve* by raising the control points, or a reject with a reason, and remove `floor_ramp` once the curve carries it.
- **Inert dimensions.** When `roof == "flat"` (the only style worth keeping), `taper`, `ramp_end`, `flat_top` and `min_slope` do nothing: 4 of 17 continuous dimensions. `shape_n` does nothing when the roof is not flat. `floor_wall = min(floor_wall, wall)` (L19) makes a flat plateau. Multivariate TPE wastes trials learning nothing on these. Drop roof styles from the search; make `n` continuous in [2.5, 10] (10 ≈ a rectangle with a corner radius); search `floor_wall_ratio ∈ [0.6, 1]`; constrain `lip_r ≤ floor_wall − 1.0`.
- **The categorical `shape_n` with 0 = rectangle** is a discontinuity in an otherwise continuous family. Replace it with continuous n.

### D3. Reject vs repair (high)

- **Rejects (build failure, clash, clearance) are PRUNED with constraints defaulting to `[0.0]`** (`search_v2.py:68`). Optuna 5 calls `constraints_func` for PRUNED trials too, so rejects are recorded as *feasible pruned* trials, and the sampler never learns where the infeasible region is.
  - Better: complete them as infeasible with a violation per reason (clearance deficit in mm, fold depth in mm, build error = 1).
  - Better still, screen with cheap predictors (fold margin, clearance from the solve above, exit area) **before** creating the trial, by rejection sampling inside `suggest`.
- **Constraint units are mixed.** Passage mm² (hundreds), Q L/s (tenths) and clearance mm are summed by TPE's infeasible score (`_get_infeasible_trial_score` = sum of positive violations). Infeasible trials are therefore ranked by passage area alone. Normalise each violation by a scale (for example passage/50 mm², Q/0.1 L/s, mm/0.5).
- **Constraint vectors have different lengths** for non-simulated trials (1 value) and simulated trials (5 to 6 values). Also, `constraints_func` is deprecated in Optuna 5.0 (a FutureWarning, removed in 7.0); use `trial.set_constraint`-style storage.
- **`WORST["hotend_wash"] = 2.0`** is not a worst case: ratios above 2 occur (w126 cone nozzle ratio 2.51).

### D4. Objectives and metrics (high or medium)

- **Five objectives are too many** for about 60 trials of 15 minutes: a 5D Pareto front contains almost everything. Use 3:
  - `net_cooling = cp06 − 0.5 × hotend_cp06` (absolute, as in `net_score`);
  - `front_coverage` = the mean cp06 of the 3 weakest sectors (or the weakest sector's cp06);
  - `mass_or_support` (duct volume or outside overhang).

  Make clearance (solved) and passage overhang (graded) constraints, not objectives.
- **`uniformity8 = min/max` of sector mean speed** (`post_v2.py:44`) can be raised by *weakening the strongest sector*; it is noisy and fights cooling power. For the split duct the real target is "air on the front sectors", which is an absolute quantity. Use sector cp06 minima, not a ratio.
- **`hotend_wash` as an objective is a ratio to the band speed**, so it double-counts cooling power. `net_score` uses the absolute shell cp06. Pick one; prefer the absolute value.
- **The aim metric assumes one jet from +Y** (a plane at y = nozzle + 6 mm, `post_v2.py:55-57`). Generalise it before the split: inward radial flux through a cylinder r = 6 mm, below 2.5 mm, per sector. Add a **per-arm flow split** (flux through each arm's exit plane) so a starved arm is visible.
- **Gaming risks to watch:**
  - A jet tuned to land exactly in the 0.2 to 1.3 mm band and 3 to 12 mm ring. That is 2 to 3 cells, the first next to the no-slip wall, at a raised viscosity of 3e-4 m²/s (20 × air, Re 200), so near-wall diffusion is exaggerated.
  - Tiny fast mouths (guarded by Q ≥ 0.6 and the exit area).
  - Tilting toward the cone (the cone rewards a falling jet; flat-bed gains saturate at 1.05 to 1.11).

  Keep ranking on both scenarios, and report p = 0.5 / 0.8 rank stability per batch.
- **0.036 s screening vs 0.06 s settled.** The only paired evidence is the old search: trial values at 0.036 s against the settled d0 to d4 (old first-layer and quadrant metrics).

  | design | first-layer, 0.036 s → 0.06 s | uniformity, 0.036 s → 0.06 s |
  |---|---|---|
  | d0 | 1.061 → 1.05 | 0.356 → 0.32 |
  | d3 | 0.993 → 0.98 | 0.283 → 0.28 |
  | d4 | 0.951 → 0.94 | 0.316 → 0.30 |
  | d2 | 0.782 → 0.75 | 0.556 → 0.54 |
  | d1 | 0.761 → 0.74 | 0.591 → 0.56 |

  The ranking is identical on both metrics, with a uniform bias of 1 to 4 % (uniformity up to 10 %). But these are selected winners of one legacy family, on old metrics. Before the full search, run c20x, w55, w126 and the b3d control at 0.036 s on the cone (4 sims; the 0.06 s results already exist), compute Spearman ρ on net, cp06 and uniformity8, and accept the screen if ρ ≥ 0.9 and no pair within 3 % flips. Also log Q(t) and band speed against time (OpenLB writes only the final fan state now), so settling can be checked per run.

---

## E. Testing and reproducibility

### E1. The minimal suite that would have caught every listed error (pytest, about 2 minutes, no sims)

1. `test_golden_volumes`: d0, v2_d0_b3d and c20x air/outer/duct volumes within 0.5 % of stored values, **plus occupied = signed within 0.5 %**. Catches #1 (stale cache), #2 (a frame change), the fold, and #4 when run on the npz.
2. `test_cache_isolation`: build P, mutate one value in place, build again, and the volume must change. Then build a deep copy and get an identical hash. Catches #1.
3. `test_fold_free` over all `duct/params/v2_*.json` and the `--variants` set: the fold predictor and the bend radius. **Would fail today on every bezier3d design.**
4. `test_property_random_specs` (seeded, 200 draws from SPACE, cheap fold, offset and outline checks only; 20 of them through the full mesh build): each must either build a valid single solid that passes all invariants, or raise `SpecError(code)` with a code from a fixed list. No other exception and no silent success are allowed. Catches #3, #6 and #7 (clearance becomes a code), and the floor_ramp side effects.
5. `test_mesh_handoff_roundtrip`: npz → manifold → identical vertex/face arrays and volume; STL export → reload must **not** be used in the pipeline (assert by grep or by a monkeypatched loader). Catches #4b.
6. `test_fluid_contains_duct`: build the fluid domain for c20x geometry-only and assert the solid-voxel count in the duct box equals the expected count within 3 %. Catches #4a and #4b and the tautology.
7. `test_identity`: the design ID is the hash of the canonical spec without `name`/`note`; the output directory is derived from the ID; a file whose `name` field differs from its filename fails loading. Catches #5.
8. `test_exit_area`: the exit area computed from the spec (outline polygon, including the lip) equals the value `score_v2` uses; no regex. Catches #6.
9. `test_postprocess_sanity` on stored `runs/*_res.npz` (unloaded fan → INVALID). Would have flagged the 32 corrupted trials of the old search.

### E2. Identity and versioning (high)

- **Design ID = sha1 of the canonical spec** (sorted JSON, floats rounded to 1e-6, `schema` version included, `name`/`note` excluded). Store artifacts in `duct/out/<id>/`. Keep `duct/params/<label>.json` as human labels that point to an ID, or store the label inside the manifest.
- **Searches write specs to `runs/<study>/<trial>/spec.json`**, not into `duct/params/` (today `duct/params` holds n0 to n59, o0 to o6 and the w* files from searches, mixed with real designs).
- The manifest records the builder git SHA (or a hash of the `duct/geom/` files), so stale artifacts are detectable: d0 has no `_mesh.npz` and silently uses the STL fallback path.

### E3. Structured reporting (medium)

- **Each stage writes `stage.json`**:

  ```
  {stage, spec_id, inputs: {path: sha}, outputs: {path: sha}, status: ok|reject|error, reason_code, metrics: {...}, invariants: {...}, wall_s, peak_rss_mb}
  ```

  `check_duct` then emits `{"clearance": {"heater_block": 5.31, ...}, "overlaps": {...}, "lowest_above_tip": 0.60}` with full precision. Today it prints with one decimal and regexes the text back, so 2.96 mm prints as "3.0 ... TOO CLOSE" while `score_v2` parses 3.0 and computes zero violation.
- **Replace `quick_v2.sh` with a Python driver**, one function per stage, reading and writing manifests. Keep the shell only as the `guard` wrapper. This also removes:
  - the builder detection by grepping `"builder": "base_v2"` with exact spacing (`quick_v2.sh:8`), which silently falls back to `stock_like_cq.py` when the key is missing;
  - the double CAD build per run (`check_v2` builds everything, then the cq step builds again);
  - the four builds per full-stage trial (`search_v2` calls `quick_v2.sh` twice).

---

## F. Split-duct readiness

### F1. Top risks

1. **Folds at the split and at the arms' bends** (blocker). Arms that wrap the nozzle bend with radii of about 10 to 20 mm while carrying sections 8 to 14 mm wide; the trunk-to-arm split is a sharp change in direction. With today's frames and station spacing the lofts *will* fold, and nothing catches it. Prerequisite: Path, the fold predictor and arc-length stations (A3 steps 1 and 4).
2. **The lift.** Arms near the bed engage `z_min_above_tip` all the way along, so expect the 54 to 68° kinks seen in r6 and r10. Move the floor limit into the curve first.
3. **The asymmetric heater block.** The block spans x -7.9..15.1 mm in the nozzle frame (y ±8, z 6..17.5). A symmetric pair is clearance-limited by the +x arm only, so clearance must be solved and checked **per arm**. The symmetric mode uses the worse of the two.
4. **Frame singularity.** "Arms pointing straight at the bed" means a vertical tangent, which makes `_frames3d` raise. A rotation-minimising frame with a roof reference (print-up projected) is needed.
5. **Booleans for two arms.** Build `air = trunk_air ∪ armA_air ∪ armB_air` and `outer = trunk_outer ∪ armA_outer ∪ armB_outer`, then `duct = outer − air`. The splitter is whatever remains between the two air solids. Invariants:
   - the air solids of A and B do not intersect beyond the split point (manifold intersection volume < 0.1 mm³);
   - the splitter is at least 1.2 mm thick everywhere (min distance between air surfaces ≥ 1.2 mm past the split);
   - `duct` is one component.

   **Mirror at the spec level** (mirror the control points and exit, then build), not by mirroring the solid. Mirroring a solid reverses orientation, giving negative-volume lofts and inverted meshes: exactly the failure class found here.
6. **Fan operating point and guards.** Total exit area = the sum of both mouths (guard ≥ 40 to 60 mm², DESIGN.md). Add a per-arm flow split (each arm 35 to 65 % of Q, or reject as a starved arm). The duct-volume guard must cover the whole duct, not "the largest component", or a detached arm is silently dropped.
7. **The metrics are single-jet.** The aim plane at +6 mm in y, the uniformity ratio and the hot-end ratio need the changes in D4 before the first split sim, or the first batch is uninterpretable.

### F2. Decisions to make now

- **Print orientation stays ring-plate-flat.** Print-up = (0, -0.906, 0.423) has **zero x component**, so the mirror plane x = 0 is a symmetry plane of the print direction and mirrored arms have mirrored overhang. Good. Consequences:
  - A splitter wall in the x = 0 plane contains print-up, so it is vertical in print and needs no support.
  - Arm segments running in ±x are horizontal in print, so their roofs need slopes ≥ 45° in the print frame.
  - Segments that turn toward -Y run "upward" in print (benign).
  - Decide the roof rule per arm from the frame, not "always -u".
- **Splitter thickness 1.5 mm** (≥ 2 lines at 0.66 mm width), with a leading edge chamfered or pointed toward the flow. That edge faces up in print (y-flow is mostly print-up), so it needs no support.
- **Symmetric by default, asymmetric as a flag** (R4). With the asymmetric heater block, also allow an "asymmetric exit offsets only" mode (same arm shape, per-arm clearance solve). That probably captures most of the gain at half the dimensions.
- **Passage criterion for the split phase:** decide now whether it is "zero at 45°" (R5.2) or the graded 30° criterion, and implement it in `score_v2` before the first split search.
- **Kernel decision (C2)** before writing the arm builder. Do not build arms on the STL round trip.

### F3. Minimum groundwork before the first split-duct line of code

Invariants and sim sanity checks; Path with true frames, curve-level floor limit and arc-length stations; footprint flange; spec, ID and manifest; aim and front-coverage metrics generalised; search fixes (D1). See the ordered list at the end.

---

## G. Other findings

- **Docs that contradict the code or the measurements:**
  - `base_v2_cq.py:9` says "parallel-transport frames"; L70-71 and BASE_V2_PARAMS say world-down projection.
  - BASE_V2_PARAMS: "Every key is optional" (it isn't: `entry`, `exit`, `path.lead_*`, `n_stations` and `wall` are required). It also describes `exit.floor_wall` as "floor lip at the exit", but the code thins the +u wall along the whole path.
  - HANDOFF and SUMMARY: "fused to the base with real overlap" (36 mm² of contact; c20x overlap -3.5 mm³).
  - "`--variants` all pass" (the bezier3d variants are self-intersecting).
  - `v2_geo_w55.json` note: "base v2 reproduction of d0" (stale).
  - DESIGN.md plan step 0: "parallel-transport frame".
  - AIM_BATCH: "30° passage about 19 mm²" against d0's 245 mm². Correct, but it reflects the frame change, and the much larger outside overhang of the bezier3d designs (680 to 1,050 mm²) is mostly the fold artifact. That is not stated anywhere.
- **The clash check misses the fan housing** (`check_duct.py:13` lists V6, base and body parts; the blower is not among them). DESIGN.md asks for it. The c20x flap reaches 3.46 mm upstream of the interface. It does not touch the housing today, but nothing would notice if it did. The clearance check covers only the heater block and the nozzle part (the heat break and heat sink were asked for). The heater block is found by a magic volume window, 3000 < V < 3300 (L22). Clearance uses unseeded random sampling (L23-24): with 150k samples the error is small, but it is not deterministic, unlike the search's claim.
- **Duplicated code:** three copies of the builders and pipeline (`duct/`, `designs/split_duct_v0/duct/`, `designs/single_exit_v1/code/`). `build_stock_like.py` and `quick_stock.sh` already differ between `duct/` and `designs/split_duct_v0/duct/`. Pick `duct/` as the only live copy and make the archives read-only snapshots, with a README pointer to the commit.
- **Dead or legacy code to retire from `duct/`:** `duct_cq.py`, `build_duct.py`, `optimize.py`, `overnight_*.py`, `quick.sh`, and `quick_stock.sh` once d0 to d4 have v2 specs. `stock_like_cq.py` is still the default builder in `quick_v2.sh:8` when the `builder` key is missing.
- **Fragile environment-variable plumbing:** `SCENARIO`, `CONE_TAG`, `CONE_SLOPE`, `CONE_TOP_R`, `BED_DROP`, `PHYS_T`, `NO_SIM`, `PASSAGE_TOL`, `WASH_LIMIT`, `WASH_WEIGHT`, `DUCT_STL`, `DESIGN`, `BASE`, `SOLID_FROM_VTK`. `score_v2` reads `CONE_TAG` at *scoring* time, so scoring a spire run without the same environment silently reads the cone12 file. Put the scenario into a `RunSpec` written to the manifest; a stage reads the manifest, not the environment.
- **Three venvs:** keep them (CadQuery and OpenLB tooling conflict), but make the Python driver call each through one table `VENV = {"cad": ..., "mesh": ..., "opt": ...}`, with a startup self-test that imports each stack. Hard-coded interpreter paths are now spread over 6 scripts.
- **Performance traps:**
  - `frame_at` recomputes `prm(P)` and an md5 of the whole spec on every call (thousands per build). A Path object with cached arrays removes this.
  - The geometry is built 2× per `quick_v2` run and 4× per full-stage trial.
  - The bezier3d meshes are 10× heavier (25k vs 2.4k triangles) because of OCC tessellation of twisted ruled faces. The direct mesher (C2) produces about 2 × stations × vertices triangles.
- **Unit and physics caveat:** `PHYS_CHAR_VISCOSITY = 3e-4` (20 × air, Re about 200 at 3 m/s and 20 mm) with Smagorinsky 0.1. Fine for ranking only if checked. A one-off rerun of d0 and c20x at a lower viscosity, or at 0.35 mm on a cropped domain, would show whether the near-wall band metric ranks the same.

---

## Proposed order of work before the split duct

| # | Item | Effort |
|---|---|---|
| 1 | `duct/geom/invariants.py`: fold predictor, occupied vs signed volume, duct and fuse volume balance, minimum base contact, honest component drops. Wire it into `check_v2` and `build_stock_like`, and fail on violation. | S |
| 2 | Sim sanity checks: an INVALID flag for Q > 1.3 L/s or dP < 30 Pa, and a solid-voxel count of the duct in the final fluid geometry (replacing the npz-vs-itself guard). Re-tag the 32 corrupted old trials in the archive. | S |
| 3 | Content-hash design IDs, `out/<id>/`, a `stage.json` manifest per stage; JSON output from `check_v2`, `check_duct`, `overhang_check` and `post_v2`; remove the regex scraping in `score_v2` and `quick_v2.sh`. | M |
| 4 | Typed `DuctSpec`: one place for defaults, unknown and mode-invalid keys rejected, the `name` field derived from the file name. Load the existing v2 JSON files through it. | S |
| 5 | Path object: true-tangent frames, rotation-minimising fallback near vertical, arc-length stations with dedupe, floor limit inside the curve. Remove the station lift and `floor_ramp`. Golden tests on d0-b3d and c20x (no folds, volumes recorded). | M |
| 6 | Footprint flange from the base interface slice: bond pads, transitions of at least 45° in the print frame. Add `excess_ring_mm3`, `thick_duct_mm3` and `duct_volume_mm3` checks and the score term. | M |
| 7 | Direct ruled-loft mesher (numpy) feeding manifold3d; npz-only hand-off; CadQuery STEP for finalists with a volume parity test. | M |
| 8 | 3D wall check on the mesh (passage surface to outer surface, 1st percentile ≥ 1.0 mm), and the lip knife-edge rule `lip_r ≤ floor_wall − 1.0`. | S |
| 9 | Exit placement solved from `clearance_gap` and `lip_bottom_z`, so `exit_y` and `z_center` are no longer searched. | M |
| 10 | Metrics for two jets: radial aim flux by sector, per-arm flow split, front coverage (weakest-3-sector cp06), absolute hot-end cp06. Keep the old metrics for continuity. | S |
| 11 | Search fixes: bezier3d + aim space, inert dimensions removed, continuous n, a passage criterion that can be met, normalised constraints, rejects recorded as infeasible, a new seed per chunk, 3 objectives. Then the 4-design 0.036 s vs 0.06 s ranking check (needs the owner's go-ahead for 4 sims). | M |
| 12 | Freeze and archive the legacy builders and their copies, retire dead scripts, fix the docs listed in G. | S |

Only after items 1 to 8 should the N-branch builder (trunk + arms, spec-level mirroring, splitter as the gap between air solids, per-arm clearance) be written. Its first test is the R4 baseline: split-d0 (trunk to x = 0, two half-width side-by-side mouths) must be fold-free, a single solid, and within a few percent of the single duct's air volume.
