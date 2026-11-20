"""Drawing helpers that more than one page needs (nothing here is registered as a figure)"""

from typing import Any

import base_v2_cq as builder
import numpy as np

# Any is kept here because a spec is parsed JSON: its values are mixed types, and the builder reads them by key.
Spec = dict[str, Any]
FloatArray = np.ndarray


def outline_2d(spec: Spec, t: float, **kwargs: Any) -> FloatArray:
    """Section outline at path position `t` in the section plane: (side, u) coordinates relative to the section centre, mm"""
    centre, _, side, up, _ = builder.frame_at(spec, t)
    points = np.asarray(builder.section_pts(spec, t, **kwargs))
    return np.stack([(points - centre) @ side, (points - centre) @ up], axis=1)


def closed(points: FloatArray) -> FloatArray:
    """`points` with the first point repeated at the end, so that a line along them is a loop"""
    return np.vstack([points, points[:1]])
