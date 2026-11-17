"""Side-by-side airflow pictures of several stored runs on one colour scale (speed in m/s, the project's 75 m/s per lattice unit scale).

usage: scripts/py -I duct/compare_airflow.py <out dir> <label>=<run base> [<label>=<run base> ...]
<run base> is the path of a run without suffix, e.g. <run dir>/res (reads res.json, res_res.npz and res.metrics_v2.json). Writes
01_plane_yz_nozzle.png (vertical plane through the nozzle axis along Y), 02_plane_xz_nozzle.png (along X),
03_bed_level_speed.png (horizontal plane 0.75 mm above the cone's top disc, the middle of the cooling band) and 04_sector_speed.png
(band-mean speed in the eight 45 degree sectors). Every panel of a picture shares the colour scale and the axes (nozzle frame, mm).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SPEED_SCALE = 75.0  # m/s per lattice unit (sim/post_v2.py)
HALF_WIDTH_MM = 28.0
Z_RANGE_MM = (-14.0, 14.0)  # above the usual bed plane
BAND_HEIGHT_MM = 0.75
SECTOR_NAMES = ["+X", "+X+Y", "+Y", "-X+Y", "-X", "-X-Y", "-Y", "+X-Y"]
V_MAX = 8.0


class Run:
    """One stored run: its speed field (NaN in solids) and grid geometry."""

    def __init__(self, label: str, base: str) -> None:
        self.label = label
        meta = json.loads(Path(base + ".json").read_text())
        fields = np.load(base + "_res.npz")
        self.metrics = json.loads(Path(base + ".metrics_v2.json").read_text())
        self.dx = float(meta["dx"])
        self.origin = np.array(meta["origin"], float)
        self.nozzle = np.array(meta["nozzles"][0], float)
        self.bed_flat = float(meta["bed_z_flat"])
        speed = np.sqrt(fields["ux"] ** 2 + fields["uy"] ** 2 + fields["uz"] ** 2) * SPEED_SCALE
        speed[fields["solid"]] = np.nan
        self.speed = speed

    def axis(self, n: int, k: int) -> np.ndarray:
        return self.origin[k] + (np.arange(n) + 0.5) * self.dx

    def index(self, value: float, k: int) -> int:
        return int(np.clip(round((value - self.origin[k]) / self.dx - 0.5), 0, self.speed.shape[k] - 1))


def draw(runs: list[Run], extract, extent, labels, title: str, path: Path) -> None:
    """One row of panels: `extract(run)` gives the 2D array (first axis horizontal), `extent` the nozzle-frame limits."""
    fig, axes = plt.subplots(1, len(runs), figsize=(5.2 * len(runs), 4.6), squeeze=False, constrained_layout=True)
    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("0.55")
    image = None
    for ax, run in zip(axes[0], runs, strict=True):
        image = ax.imshow(extract(run).T, origin="lower", extent=extent, cmap=cmap, vmin=0, vmax=V_MAX, aspect="equal")
        ax.plot([0], [0], "w+", ms=10)
        ax.set_title(run.label, fontsize=10)
        ax.set_xlabel(labels[0])
        ax.set_ylabel(labels[1])
    fig.colorbar(image, ax=axes[0], label="speed (m/s), solids grey", shrink=0.8)
    fig.suptitle(title)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def vertical_plane(run: Run, along: int):
    """Speed in the plane through the nozzle axis, varying along axis `along` (0 = X, 1 = Y) and Z; windowed to the picture."""
    fixed = 1 - along
    n = run.speed.shape[along]
    i_fixed = run.index(run.nozzle[fixed], fixed)
    plane = run.speed[i_fixed, :, :] if fixed == 0 else run.speed[:, i_fixed, :]
    a = run.axis(n, along) - run.nozzle[along]
    z = run.axis(run.speed.shape[2], 2) - run.bed_flat
    rows = np.where(np.abs(a) <= HALF_WIDTH_MM)[0]
    cols = np.where((z >= Z_RANGE_MM[0]) & (z <= Z_RANGE_MM[1]))[0]
    return plane[np.ix_(rows, cols)]


def bed_level(run: Run):
    """Speed in the horizontal plane BAND_HEIGHT_MM above the cone's top disc."""
    k = run.index(run.bed_flat + BAND_HEIGHT_MM, 2)
    x = run.axis(run.speed.shape[0], 0) - run.nozzle[0]
    y = run.axis(run.speed.shape[1], 1) - run.nozzle[1]
    i = np.where(np.abs(x) <= HALF_WIDTH_MM)[0]
    j = np.where(np.abs(y) <= HALF_WIDTH_MM)[0]
    return run.speed[np.ix_(i, j, [k])][:, :, 0]


def sector_bars(runs: list[Run], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 4), constrained_layout=True)
    width = 0.8 / len(runs)
    for n, run in enumerate(runs):
        ax.bar(np.arange(8) + n * width, run.metrics["sector_speed"], width, label=run.label)
    ax.set_xticks(np.arange(8) + 0.4 - width / 2, SECTOR_NAMES)
    ax.set_ylabel("band-mean speed (m/s)")
    ax.set_xlabel("sector of the cooling band around the nozzle (45 degrees each, counter-clockwise from +X)")
    ax.legend()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main(argv: list[str]) -> int:
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    runs = [Run(*arg.split("=", 1)) for arg in argv[1:]]
    w = HALF_WIDTH_MM
    z0, z1 = Z_RANGE_MM
    title = "speed in the plane through the nozzle axis (nozzle frame: y along the Y axis, z above the usual bed plane)"
    draw(
        runs,
        lambda r: vertical_plane(r, 1),
        (-w, w, z0, z1),
        ("y (mm)", "z (mm)"),
        title,
        out / "01_plane_yz_nozzle.png",
    )
    title = "speed in the plane through the nozzle axis along X"
    draw(
        runs,
        lambda r: vertical_plane(r, 0),
        (-w, w, z0, z1),
        ("x (mm)", "z (mm)"),
        title,
        out / "02_plane_xz_nozzle.png",
    )
    title = (
        "speed at bed level: horizontal plane %.2f mm above the cone's top disc (cone slope falls away below it)"
        % BAND_HEIGHT_MM
    )
    draw(runs, bed_level, (-w, w, -w, w), ("x (mm)", "y (mm)"), title, out / "03_bed_level_speed.png")
    sector_bars(runs, out / "04_sector_speed.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
