"""The look of every doc picture: sizes, fonts and the colours that carry a meaning.

The docs show a picture at about 800 px wide. A figure is `WIDTH` inches wide and saved at `DPI`, so a font of `FONT_SMALL`
points is about 11 px on the page, the smallest text a picture may carry."""

import matplotlib
from matplotlib.figure import Figure

DPI = 150
WIDTH = 9.0  # inches; 800 px / (WIDTH * DPI) is the scale at which the docs show it
FONT_SMALL = 9  # tick labels, callouts
FONT_BASE = 10  # axis labels, legends
FONT_LABEL = 11  # words written onto the picture
FONT_TITLE = 12

# colours that mean something, the same in every picture
FLOW = "#2ca02c"  # along the flow
AIR = "#1f77b4"  # the air passage; also "toward the floor"
OUTER = "#d95f02"  # the outer shell; also "sideways"
FLOOR = AIR
SIDEWAYS = OUTER
OK = FLOW  # a design or check that passes
FOLD = "#d62728"  # a fold in a loft: a failed check
AIR_FILL = "#bcd6ea"
OUTER_FILL = "#f6d3b8"
PATH = "#222222"
GRID = "#dddddd"
MUTED = "#888888"
BOX_EDGE = "#999999"


def new_figure(height: float) -> Figure:
    """An empty figure `WIDTH` wide and `height` inches tall, with the fonts of this module set"""
    matplotlib.rcParams.update(
        {
            "font.size": FONT_BASE,
            "axes.titlesize": FONT_LABEL,
            "axes.labelsize": FONT_BASE,
            "xtick.labelsize": FONT_SMALL,
            "ytick.labelsize": FONT_SMALL,
            "legend.fontsize": FONT_SMALL,
            "figure.titlesize": FONT_TITLE,
        }
    )
    return Figure(figsize=(WIDTH, height))
