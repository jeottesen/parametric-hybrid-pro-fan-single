# Notes

## Printed parts of the printhead: fetched, not stored
- **Source:** <https://github.com/jeottesen/e3d-big-box-manual-rebuild> (a rebuild of the E3D BigBox build manual), folder `downloads/printed-parts/`, at the commit pinned in `data/models.lock.json`. Its STEP files are adapted from the BigBox design files by Bigbox3DP (E3D), Thingiverse thing 1521722, under CC BY-SA 3.0 (see that repository's `NOTICE.md`): this project credits them and does not redistribute them.
- **How it works:** `mise run models:fetch` (host python, needs the network) downloads the parts into `<artifact root>/models/<commit>/` and checks their SHA-256; `sim/models.py` `ensure(name)` fetches on a miss and `placed_mesh(name)` puts a part in the assembly frame of the simulations (the lock holds a rotation about z and a translation per part: each part in the source has its bounding box on the origin). The placed parts match the files this project used to track to within 0.003 mm (99th percentile surface distance, measured when the lock was made).
- **In the lock so far:** the Hybrid fan mount, X carriage, front and rear bearing clamps and IR sensor bracket. **Not in the source** (it holds printed parts only): the E3D V6 hot end parts, the 4020 fan and the Pro printhead's parts; where those come from is open.
- Files derived from these parts (placed or cut copies, `*_print_part.step`, `base_stock.stl`) are adaptations of CC BY-SA material: generate them locally, do not commit them.

- Fan seating (Hybrid v2): the file's fan and the mount's ear holes share axis (0, 0.91, -0.42) but the fan sits 4.5 mm off along it. Fan ear holes (3 mm): (284.4,-207.1,507.2) (319.8,-207.1,507.2) (284.4,-222.0,475.1);
  mount holes: (284.4,-203.3,504.7) (319.1,-203.3,504.7) (284.4,-217.9,473.2). Least-squares translation (-0.23, 3.9, -2.3), residuals <= 0.5 mm (the hole pitch differs by 0.7 mm). `*_seat` designs use it.
