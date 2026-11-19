"""The aim turned up and down and left and right on fl05, as a side view (a cut through the passage) and a top view (issue #21).

    scripts/py -I duct/render_aim_views.py <out folder> [--design v2_fs_t35_fl05] [--findings]

`--findings` draws only the default top row at three asks (-60, 0 and +90 degrees), as large plain panels for the findings page: findings/mouth_cannot_turn_left.png.

The aim is `path.aim.elev` (degrees below horizontal: the side view, turning the jet up or down) and `path.aim.az` (degrees from -y, the direction away from the blower, positive toward +x: the top view, turning it left or right). Only the
direction of the path's last handle changes: P0 (the blower), P3 (the mouth centre) and the handle lengths stay where they are, so the path is the same cubic Bezier bent differently. The sections along it are placed by frames
whose yaw is rate limited (`path.yaw_rate_k`, 0.08 by default): the path's end tangent follows the azimuth, the mouth plane does not. The side view cuts every outline of the air passage and of the outer shell by the plane x = the
mouth's x; the passage is white, the wall grey, the hot end is cut by the same plane. The verdict in each title is the fold test of duct/mouth_study.py. Nozzle frame, mm."""

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "duct", ROOT / "sim"):
    sys.path.insert(0, str(folder))

import base_v2_cq as builder
import exit_region
import mouth_study

from designs import DESIGNS, load_parts

SIDE_ELEVATIONS = (0.0, 10.0, 20.29, 30.0, 40.0)
TOP_AZIMUTHS = (-60.0, -30.0, 0.0, 30.0, 60.0, 90.0)
STATUS_EDGE = {"ok": "#1b9e77", "exterior-only fold": "#d95f02", "passage fold": "#e7298a"}
HOT_END_SLICE_Z_MM = 11.5  # the top view cuts the hot end at the middle of the heater block
VIEW_Y_MM, VIEW_Z_MM = (-24.0, 50.0), (-4.0, 24.0)
TOP_ROWS = (
    ("default: yaw_rate_k 0.08, flange exterior", None, None),
    ("yaw_rate_k 0.45, offset exterior (the mouth can turn)", 0.45, "offset"),
)
ARROW_MM = 10.0


def _stations(spec: dict) -> tuple[list[np.ndarray], list[np.ndarray]]:
    outer_specs, air_specs = builder.station_specs(spec)
    outer = [np.array(builder.section_pts(spec, t, **kw)) for t, kw in outer_specs]
    air = [np.array(builder.section_pts(spec, t, **kw)) for t, kw in air_specs]
    return outer, air


def _cut_by_plane(outline: np.ndarray, axis: int, value: float) -> np.ndarray:
    """the points where the closed outline crosses the plane `axis` = `value`"""
    closed = np.vstack([outline, outline[:1]])
    side = closed[:, axis] - value
    points = []
    for k in range(len(closed) - 1):
        if side[k] * side[k + 1] < 0:
            share = side[k] / (side[k] - side[k + 1])
            points.append(closed[k] + share * (closed[k + 1] - closed[k]))
    return np.array(points)


def _lumen(outlines: list[np.ndarray], axis: int, value: float, across: int) -> tuple[np.ndarray, np.ndarray]:
    """the two edges (low and high in `across`) of the passage or shell cut by the plane, from the entry to the mouth, as (n, 2) arrays of the two other coordinates"""
    keep = [k for k in range(3) if k != axis]
    low, high = [], []
    for outline in outlines:
        cut = _cut_by_plane(outline, axis, value)
        if len(cut) < 2:
            continue
        order = np.argsort(cut[:, across])
        low.append(cut[order[0]][keep])
        high.append(cut[order[-1]][keep])
    return np.array(low), np.array(high)


def _hot_end_cut(axis: int, value: float) -> list[np.ndarray]:
    """the outlines of the hot end (nozzle, heater block, heat break, heatsink) cut by the plane, in the two other coordinates"""
    keep = [k for k in range(3) if k != axis]
    normal = np.zeros(3)
    normal[axis] = 1.0
    origin = np.zeros(3)
    origin[axis] = value
    outlines = []
    for mesh in load_parts(dict(DESIGNS[exit_region.STOCK_DESIGN]))["v6"]:
        section = exit_region._to_nozzle_frame(mesh).section(plane_origin=origin, plane_normal=normal)
        if section is not None:
            outlines += [np.asarray(line)[:, keep] for line in section.discrete]
    return outlines


def verdict(spec: dict) -> str:
    """ok, exterior-only fold, passage fold or other (the cell classification of duct/mouth_study.py)"""
    status = mouth_study.classify_cell(spec)["status"]
    for key in STATUS_EDGE:
        if status.startswith(key):
            return key
    return "other"


def _aimed(spec: dict, elev: float, az: float, yaw_rate_k: float | None = None, exterior: str | None = None) -> dict:
    """`spec` with the aim turned, optionally with another yaw-rate limit of the section frames (path.yaw_rate_k) and exterior construction"""
    out = copy.deepcopy(spec)
    out["path"]["aim"] = {"elev": elev, "az": az}
    if yaw_rate_k is not None:
        out["path"]["yaw_rate_k"] = yaw_rate_k
    if exterior:
        out["exterior"] = {"mode": exterior}
    return out


def _mouth_direction(spec: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(centre of the mouth, unit normal of the mouth plane: the way the walls point, unit end tangent of the path)"""
    centre, normal, *_ = builder.frame_at(spec, 1.0)
    curve, _ = builder._curve(spec)
    tangent = np.array(curve(1.0)[0]) - np.array(curve(0.999)[0])
    return centre, normal / np.linalg.norm(normal), tangent / np.linalg.norm(tangent)


def _save(fig: Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=100, facecolor="white", bbox_inches="tight")
    return path


def render_side_view(spec: dict, out: Path) -> Path:
    """the passage and its walls cut by the plane through the mouth centre, for aims of 0 to 40 degrees below horizontal at azimuth 0; the exterior outline is orange where it folds"""
    fig = Figure(figsize=(7.0 * 3, 4.6 * 2))
    FigureCanvasAgg(fig)
    axes = fig.subplots(2, 3).ravel()
    x_plane = spec["exit"]["x_center"]
    hot_end = _hot_end_cut(0, x_plane)
    for ax, elevation in zip(axes, SIDE_ELEVATIONS, strict=False):
        variant = _aimed(spec, elevation, 0.0)
        status = verdict(variant)
        try:
            outer, air = _stations(variant)
            o_low, o_high = _lumen(outer, 0, x_plane, 2)
            a_low, a_high = _lumen(air, 0, x_plane, 2)
            edge = "#d95f02" if status == "exterior-only fold" else "#555555"
            ax.add_patch(
                Polygon(
                    np.vstack([o_low, o_high[::-1]]), closed=True, facecolor="#b8b8b8", edgecolor=edge, linewidth=1.2
                )
            )
            ax.add_patch(
                Polygon(
                    np.vstack([a_low, a_high[::-1]]), closed=True, facecolor="white", edgecolor="#1b9e77", linewidth=1.2
                )
            )
            centre, normal, _ = _mouth_direction(variant)
            arrow = dict(arrowstyle="->", color="#e41a1c", linewidth=1.8)
            ax.annotate("", xy=centre[[1, 2]] + normal[[1, 2]] * ARROW_MM, xytext=centre[[1, 2]], arrowprops=arrow)
        except (ValueError, IndexError) as error:
            ax.text(0.5, 0.5, f"not built:\n{str(error)[:70]}", transform=ax.transAxes, ha="center", fontsize=8)
        for line in hot_end:
            ax.plot(*line.T, color="#7f6a00", linewidth=1.2)
        ax.plot(0.0, 0.0, marker="v", color="#c0392b", markersize=8)
        ax.set_xlim(*VIEW_Y_MM)
        ax.set_ylim(*VIEW_Z_MM)
        ax.set_aspect("equal")
        ax.set_title(
            f"aim {elevation:g} degrees below horizontal: {status}",
            fontsize=10,
            color=STATUS_EDGE.get(status, "#444444"),
        )
        ax.set_xlabel("y (mm): the nozzle axis is at 0, the blower is to the right")
        ax.set_ylabel("z above the nozzle tip (mm)")
    for ax in axes[len(SIDE_ELEVATIONS) :]:
        ax.axis("off")
    fig.suptitle(
        "Side view (turning the jet up and down): the passage (white) and its walls (grey) cut through the mouth centre, the hot end cut by the same plane in brown, the way the mouth points in red",
        fontsize=11,
    )
    return _save(fig, out / "a1_side_view.png")


def render_top_view(spec: dict, out: Path) -> Path:
    """the passage seen from above (every station outline projected) for aims of -60 to +90 degrees of azimuth at fl05's elevation, in two rows: the builder's default and a higher yaw-rate limit with the offset exterior.
    Red: the way the mouth plane points; dashed black: the path's own end tangent"""
    fig = Figure(figsize=(3.9 * len(TOP_AZIMUTHS), 5.0 * len(TOP_ROWS)))
    FigureCanvasAgg(fig)
    axes = fig.subplots(len(TOP_ROWS), len(TOP_AZIMUTHS), sharey=True)
    elevation = spec["path"]["aim"]["elev"]
    hot_end = _hot_end_cut(2, HOT_END_SLICE_Z_MM) + _hot_end_cut(2, 3.0)
    for row, (label, yaw_rate_k, exterior) in enumerate(TOP_ROWS):
        for ax, azimuth in zip(axes[row], TOP_AZIMUTHS, strict=True):
            variant = _aimed(spec, elevation, azimuth, yaw_rate_k, exterior)
            status = verdict(variant)
            outer, air = _stations(variant)
            for outlines, colour, width in ((outer, "#999999", 0.5), (air, "#1b9e77", 0.6)):
                for outline in outlines:
                    closed = np.vstack([outline, outline[:1]])
                    ax.plot(closed[:, 0], closed[:, 1], color=colour, linewidth=width)
            centre, normal, tangent = _mouth_direction(variant)
            for vector, colour, style in ((normal, "#e41a1c", "-"), (tangent, "#000000", "--")):
                flat = vector[:2] / max(np.linalg.norm(vector[:2]), 1e-9)
                arrow = dict(arrowstyle="->", color=colour, linewidth=1.6, linestyle=style)
                ax.annotate("", xy=centre[:2] + flat * ARROW_MM, xytext=centre[:2], arrowprops=arrow)
            mouth_az = np.degrees(np.arctan2(normal[0], -normal[1]))
            for line in hot_end:
                ax.plot(*line.T, color="#7f6a00", linewidth=1.2)
            ax.plot(0.0, 0.0, marker="o", color="#c0392b", markersize=6)
            ax.set_xlim(-30, 24)
            ax.set_ylim(-20, 32)
            ax.set_aspect("equal")
            ax.set_title(
                f"asked {azimuth:+g}, the mouth faces {mouth_az:+.0f} degrees\n{status}",
                fontsize=9,
                color=STATUS_EDGE.get(status, "#444444"),
            )
            ax.set_xlabel("x (mm)")
        axes[row][0].set_ylabel(f"{label}\ny (mm): the blower is at +y")
    fig.suptitle(
        f"Top view (turning the jet left and right) at an aim of {elevation:.1f} degrees down: passage outlines green, outer shell grey, hot end brown; red: the way the mouth plane points; dashed: the path's end tangent",
        fontsize=11,
    )
    return _save(fig, out / "a2_top_view.png")


FINDINGS_AZIMUTHS = (-60.0, 0.0, 90.0)
FINDINGS_FONT = 15
ASKED_COLOUR = "#1f78b4"
FACES_COLOUR = "#e41a1c"
FINDINGS_ARROW_MM = 16.0


def _turn_words(azimuth: float) -> str:
    """a turn from straight away from the blower in words: '60 degrees left', '9 degrees right', 'straight ahead'"""
    if round(azimuth) == 0:
        return "straight ahead"
    return f"{abs(azimuth):.0f} degrees {'right' if azimuth > 0 else 'left'}"


def _draw_outer_path(ax: Any, outer: list[np.ndarray]) -> None:
    """the outer outline of the duct from above: the union of the hulls of each pair of neighbouring stations, as one grey shape"""
    for first, second in zip(outer[:-1], outer[1:], strict=True):
        points = np.vstack([first[:, :2], second[:, :2]])
        hull = points[ConvexHull(points).vertices]
        ax.add_patch(Polygon(hull, closed=True, facecolor="#c8c8c8", edgecolor="#c8c8c8", linewidth=0.6))


def render_cannot_turn_left(spec: dict, out: Path) -> Path:
    """three top views at the builder's default (asked -60, 0 and +90 degrees): the path outline, the direction asked for (blue) and the one the mouth really faces (red)"""
    elevation = spec["path"]["aim"]["elev"]
    fig = Figure(figsize=(5.2 * len(FINDINGS_AZIMUTHS), 5.6))
    FigureCanvasAgg(fig)
    axes = fig.subplots(1, len(FINDINGS_AZIMUTHS), sharey=True)
    for ax, azimuth in zip(axes, FINDINGS_AZIMUTHS, strict=True):
        variant = _aimed(spec, elevation, azimuth)
        outer, _ = _stations(variant)
        _draw_outer_path(ax, outer)
        centre, normal, _ = _mouth_direction(variant)
        asked = np.array([np.sin(np.radians(azimuth)), -np.cos(np.radians(azimuth))])
        faces = normal[:2] / max(np.linalg.norm(normal[:2]), 1e-9)
        for vector, colour in ((asked, ASKED_COLOUR), (faces, FACES_COLOUR)):
            arrow = dict(arrowstyle="-|>", color=colour, linewidth=3, mutation_scale=22)
            ax.annotate("", xy=centre[:2] + vector * FINDINGS_ARROW_MM, xytext=centre[:2], arrowprops=arrow)
        mouth_az = np.degrees(np.arctan2(normal[0], -normal[1]))
        ax.set_xlim(-40, 26)
        ax.set_ylim(-10, 52)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(f"asked {_turn_words(azimuth)}\n-> faces {_turn_words(mouth_az)}", fontsize=FINDINGS_FONT)
    fig.legend(
        handles=[
            Line2D([0], [0], color=ASKED_COLOUR, linewidth=3, label="direction asked for"),
            Line2D([0], [0], color=FACES_COLOUR, linewidth=3, label="direction the mouth faces"),
        ],
        loc="lower center",
        ncol=2,
        fontsize=FINDINGS_FONT,
        frameon=False,
        bbox_to_anchor=(0.5, -0.02),
    )
    return _save(fig, out / "mouth_cannot_turn_left.png")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--design", default="v2_fs_t35_fl05")
    parser.add_argument(
        "--findings", action="store_true", help="draw only the three-panel top view for the findings page"
    )
    args = parser.parse_args(argv)
    spec = json.loads((ROOT / "duct" / "params" / f"{args.design}.json").read_text())
    if args.findings:
        print(render_cannot_turn_left(spec, args.out))
        return 0
    print(render_side_view(spec, args.out), render_top_view(spec, args.out), sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
