"""Pictures of docs/single-duct/DESIGN_EVOLUTION.md: flip-through GIFs of how the v0 duct and its airflow changed.

Every frame is one of the tracked `*_part_views.png` (or `*_assembly_views.png`) renders. The renders of one kind share
size and layout, so the frames fill the same canvas without letterbox shifts and flipping through them shows only the
duct changing. Each frame has a caption band: date, stage, one line of what changed and the file name.

The airflow GIFs follow the same rule: only pictures of one size and layout go into one GIF."""

from dataclasses import dataclass

from matplotlib.backends.backend_agg import FigureCanvasAgg
from PIL import Image

from figures import core, style

CANVAS_WIDTH_PX = 800
BAND_HEIGHT_PX = 96
FRAME_MS = 800
LAST_FRAME_MS = 3000
MAX_CAPTION_CHARS = 95  # one caption line must fit in 800 px at the style's label font
PALETTE_COLORS = 256

FIN_DROPPED = "Fin dropped, first search"
BULGE = "The bulge"
CANDIDATES_STAGE = "Final v0 candidates"
MOUTH_STAGE = "Mouth longer, lower, narrower"
AIM_STAGE = "Aim on the bed"

SINGLE = "designs/single_exit_v1/results/images/"
SPLIT = "designs/split_duct_v0/images/"
CANDIDATES = SPLIT + "candidates_2026-11-11/"


@dataclass(frozen=True)
class Frame:
    """One picture of a GIF: where it is, when it was made, its stage and what changed"""

    path: str
    date: str
    stage: str
    changed: str


# chronological: inventory dates, then design order d0..d4, the bulge, the 2026-11-11 candidates with fl05 last
_SEQUENCE = (
    ("d0", SINGLE, "d0", "2026-11-06", FIN_DROPPED, "First own duct: one wedge-shaped branch, 17 x 6.7 mm mouth"),
    ("d1", SINGLE, "d1", "2026-11-06", FIN_DROPPED, "A much wider, flatter mouth: 27 x 5.8 mm"),
    ("d2", SINGLE, "d2", "2026-11-06", FIN_DROPPED, "Slightly narrower and taller mouth: 26 x 6.5 mm"),
    ("d3", SINGLE, "d3", "2026-11-06", FIN_DROPPED, "Back to a narrow mouth, 18 x 6.9 mm, the tallest of the five"),
    ("d4", SINGLE, "d4", "2026-11-06", FIN_DROPPED, "Last of the first five: a wider, flatter 20 x 5.0 mm mouth"),
    (
        "t35",
        SPLIT,
        "fs_t35",
        "2026-11-09",
        BULGE,
        "A smooth low scoop with a thin 16 x 3.7 mm mouth and a bulging floor",
    ),
    ("h13", CANDIDATES, "v2_h13", "2026-11-11", CANDIDATES_STAGE, "Candidate with a taller 18 x 5.0 mm mouth"),
    ("h05", CANDIDATES, "v2_h05", "2026-11-11", CANDIDATES_STAGE, "Candidate with a wider 19 x 4.7 mm mouth"),
    (
        "fl05",
        CANDIDATES,
        "v2_fs_t35_fl05",
        "2026-11-11",
        CANDIDATES_STAGE,
        "The bulge with its floor trimmed up: the v0 duct",
    ),
)


def _frames(kind: str) -> tuple[Frame, ...]:
    return tuple(
        Frame(f"{folder}{stem}_{kind}_views.png", date, stage, changed)
        for _, folder, stem, date, stage, changed in _SEQUENCE
    )


def _long_date(iso: str) -> str:
    year, month, day = iso.split("-")
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{int(day)} {names[int(month) - 1]} {year}"


def _caption_band(frame: Frame) -> Image.Image:
    """The caption band: date and stage, what changed, file name"""
    name = frame.path.rsplit("/", 1)[-1]
    if len(frame.changed) > MAX_CAPTION_CHARS:
        raise ValueError(f"caption too long for {name} ({len(frame.changed)} characters): {frame.changed}")
    dpi = CANVAS_WIDTH_PX / style.WIDTH  # fonts in points then land at the size the style gives for an 800 px page
    fig = style.new_figure(BAND_HEIGHT_PX / dpi)
    fig.set_dpi(dpi)
    fig.patch.set_facecolor("white")
    fig.add_artist(fig.add_axes((0, 0, 1, 1), frameon=False).axhline(1 - 1 / BAND_HEIGHT_PX, color=style.GRID, lw=1))
    rows = (
        (f"{_long_date(frame.date)}  ·  {frame.stage}", style.FONT_TITLE, "bold", "black", 0.76),
        (frame.changed, style.FONT_LABEL, "normal", "black", 0.46),
        (name, style.FONT_SMALL, "normal", style.MUTED, 0.14),
    )
    for text, size, weight, color, y in rows:
        fig.text(0.02, y, text, fontsize=size, fontweight=weight, color=color, va="center")
    FigureCanvasAgg(fig).draw()
    band = Image.frombuffer("RGBA", fig.canvas.get_width_height(), bytes(fig.canvas.buffer_rgba()), "raw", "RGBA", 0, 1)
    return band.convert("RGB").resize((CANVAS_WIDTH_PX, BAND_HEIGHT_PX))


def _scaled(picture: Image.Image) -> Image.Image:
    height = round(picture.height * CANVAS_WIDTH_PX / picture.width)
    return picture.resize((CANVAS_WIDTH_PX, height), Image.Resampling.LANCZOS)


def _animation(frames: tuple[Frame, ...]) -> core.Animation:
    pictures = []
    for frame in frames:
        with Image.open(core.use_file(frame.path)) as source:
            pictures.append(_scaled(source.convert("RGB")))
    if len({p.size for p in pictures}) != 1:
        raise ValueError("the renders of one GIF must share one size, or the frames would shift")
    images = []
    for frame, picture in zip(frames, pictures, strict=True):
        canvas = Image.new("RGB", (CANVAS_WIDTH_PX, picture.height + BAND_HEIGHT_PX), "white")
        canvas.paste(picture, (0, 0))
        canvas.paste(_caption_band(frame), (0, picture.height))
        # one palette per frame; no dithering keeps the text sharp and the file small
        images.append(canvas.quantize(PALETTE_COLORS, dither=Image.Dither.NONE))
    return core.Animation(images, [FRAME_MS] * (len(images) - 1) + [LAST_FRAME_MS])


@core.figure("evolution.part_views", "evolution/part_views.gif")
def part_views() -> core.Animation:
    """Animation, 0.8 s a frame and 3 s on the last, looping: the ten-view renders of the duct alone on the mount base,
    nine ducts in date order, from the first wedge-shaped duct through the bulge to the final v0 duct. Same canvas for
    every frame; the caption band has date, stage, what changed and the file name."""
    return _animation(_frames("part"))


@core.figure("evolution.assembly_views", "evolution/assembly_views.gif")
def assembly_views() -> core.Animation:
    """Animation, 0.8 s a frame and 3 s on the last, looping: the six-view renders of the duct on the mount with hot
    end, blower and bed, nine ducts in date order, from the first wedge-shaped duct through the bulge to the final v0
    duct. Same canvas for every frame; the caption band has date, stage, what changed and the file name."""
    return _animation(_frames("assembly"))


def _flow(index: int, mouth: str) -> Frame:
    changed = f"Duct {index + 1} of 5 ({mouth} mouth) against the Pro bracket and the semicircular shroud"
    return Frame(f"{SINGLE}flow_d{index}_vs_pro_bbdual.png", "2026-11-06", FIN_DROPPED, changed)


# air speed of each first duct (bottom row) against the stock Pro bracket and the semicircular shroud
FLOW_FRAMES = tuple(
    _flow(i, m) for i, m in enumerate(("17 x 6.7 mm", "27 x 5.8 mm", "26 x 6.5 mm", "18 x 6.9 mm", "20 x 5.0 mm"))
)

_AIMED = "Aim 20 degrees with a thin mouth (left) against the control (right), "

# each changed duct (left) next to the unchanged control duct run in the same batch (right), in date order
CONTROL_FRAMES = (
    Frame(
        SPLIT + "aim_a10t_vs_control_flat.png",
        "2026-11-07",
        AIM_STAGE,
        "Aim 10 degrees (left) against the control (right), flat bed",
    ),
    Frame(SPLIT + "cmb_c20x_vs_control_flat.png", "2026-11-07", AIM_STAGE, _AIMED + "flat bed"),
    Frame(SPLIT + "cmb_c20x_vs_control_cone.png", "2026-11-07", AIM_STAGE, _AIMED + "cone bed"),
    Frame(
        SPLIT + "refold_c20x_vs_control_flat.png",
        "2026-11-08",
        AIM_STAGE,
        "The same aimed duct, path refolded (left), against the control, flat bed",
    ),
    Frame(
        SPLIT + "refold_c20x_vs_control_cone.png",
        "2026-11-08",
        AIM_STAGE,
        "The same aimed duct, path refolded (left), against the control, cone bed",
    ),
)

# the same duct over a flat bed and over a bed that rises toward the nozzle
BED_FRAMES = (
    Frame(
        SPLIT + "d0_cone_vs_flat.png",
        "2026-11-07",
        MOUTH_STAGE,
        "First duct over a flat bed (left) and a 45 degree cone bed (right)",
    ),
    Frame(
        SPLIT + "d0_spire_vs_flat.png",
        "2026-11-07",
        MOUTH_STAGE,
        "First duct over a flat bed (left) and a steep narrow spire (right)",
    ),
    Frame(
        SPLIT + "geo_w138_flat_vs_cone.png",
        "2026-11-07",
        MOUTH_STAGE,
        "A wide-mouth duct over a flat bed (left) and a cone bed (right)",
    ),
    Frame(
        SPLIT + "geo_w55_flat_vs_cone.png",
        "2026-11-07",
        MOUTH_STAGE,
        "A narrower-mouth duct over a flat bed (left) and a cone bed (right)",
    ),
    Frame(
        SPLIT + "fs_t35_cone_vs_flat.png",
        "2026-11-09",
        BULGE,
        "The bulge duct over a flat bed (left) and a cone bed (right)",
    ),
)

CANDIDATE_FLOW_FRAMES = (
    Frame(
        CANDIDATES + "v2_h13_airflow.png",
        "2026-11-11",
        CANDIDATES_STAGE,
        "Candidate with a taller mouth over a cone bed: two vertical planes and a bed plane",
    ),
    Frame(
        CANDIDATES + "v2_h05_airflow.png",
        "2026-11-11",
        CANDIDATES_STAGE,
        "Candidate with a wider mouth over a cone bed: two vertical planes and a bed plane",
    ),
    Frame(
        CANDIDATES + "v2_fs_t35_fl05_airflow.png",
        "2026-11-11",
        CANDIDATES_STAGE,
        "The v0 duct over a cone bed: two vertical planes and a bed plane",
    ),
)


@core.figure("evolution.flow_first_ducts", "evolution/flow_first_ducts.gif")
def flow_first_ducts() -> core.Animation:
    """Animation, 0.8 s a frame and 3 s on the last, looping: air speed of the five first ducts, each in the bottom
    row of a picture that also shows the stock Pro bracket and the semicircular shroud. Look at the bottom row."""
    return _animation(FLOW_FRAMES)


@core.figure("evolution.control_runs", "evolution/control_runs.gif")
def control_runs() -> core.Animation:
    """Animation, 0.8 s a frame and 3 s on the last, looping: the aimed ducts (left) against the control duct (right),
    the unchanged reference run in the same batch, over a flat or a cone bed. Each picture has a vertical section, a
    plan view and sector bars."""
    return _animation(CONTROL_FRAMES)


@core.figure("evolution.bed_shapes", "evolution/bed_shapes.gif")
def bed_shapes() -> core.Animation:
    """Animation, 0.8 s a frame and 3 s on the last, looping: the same duct over a flat bed (left) and over a cone or
    spire bed (right), five ducts in date order. Each picture has a vertical section, a plan view and sector bars."""
    return _animation(BED_FRAMES)


@core.figure("evolution.candidate_flow", "evolution/candidate_flow.gif")
def candidate_flow() -> core.Animation:
    """Animation, 0.8 s a frame and 3 s on the last, looping: air speed of the three final candidates over a cone bed
    (two vertical planes and a bed plane), the v0 duct last."""
    return _animation(CANDIDATE_FLOW_FRAMES)
