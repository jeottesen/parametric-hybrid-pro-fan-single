"""The parameter layers (issue #5): constants > exit > path > passage > walls, and a layer may read only the layers above it. Perturb every wall-layer key and the geometry of the layers above must not change at all:
the mouth, the path (frames) and the air shell are identical to the vertex. Would have caught: the exit placement moving the mouth when the wall got thicker (-5.5 % uniformity for 0.135 mm), the frames and loft stations of the
passage reading the flange and the wall. Needs cadquery (run under scripts/py)."""

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *

# every key of the wall layer with a value other than fl05's: (path in the spec, new value)
WALL_LAYER_PERTURBATIONS = (
    (("wall",), 2.6),
    (("exit", "floor_wall"), 1.9),
    (("flange", "side_lo"), -18.16),
    (("flange", "side_hi"), 17.53),
    (("flange", "u_lo"), -10.95),
    (("flange", "u_hi"), 10.55),
    (("flange", "hold"), 0.08),
    (("flange", "end"), 0.25),
)


def set_path(spec, path, value):
    node = spec
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value


@need("cadquery", "shapely", "numpy")
class TestLayers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import base_v2_cq as b
        from geom import mesher

        cls.b, cls.mesher = b, mesher

    def reference(self):
        return params("v2_fs_t35_fl05")

    def signature(self, spec):
        """what the layers above the walls consist of: the mouth centre, the path centres and frames, the air shell"""
        self.b._cache.clear()
        centre = self.b.frame_at(spec, 1.0)[0]
        _, centres, normals, sides, ups = self.b._frames3d(spec)
        air_vertices, air_faces = self.mesher.shells(spec)["air"]
        return {
            "mouth": centre,
            "centres": centres,
            "normals": normals,
            "sides": sides,
            "ups": ups,
            "air": air_vertices,
            "faces": air_faces,
        }

    def test_no_wall_layer_key_moves_the_layers_above(self):
        base = self.signature(self.reference())
        violations = []
        for path, value in WALL_LAYER_PERTURBATIONS:
            spec = copy.deepcopy(self.reference())
            set_path(spec, path, value)
            changed = self.signature(spec)
            for part, expected in base.items():
                if changed[part].shape != expected.shape:
                    violations.append(f"{'.'.join(path)} changes the shape of {part}")
                elif not np.array_equal(changed[part], expected):
                    violations.append(
                        f"{'.'.join(path)} moves {part} by up to {np.abs(changed[part] - expected).max():.3f} mm"
                    )
        self.assertEqual(violations, [], "wall-layer keys reach up into the layers above")


if __name__ == "__main__":
    unittest.main()
