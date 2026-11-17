"""duct/mount_cq.py: our own fan mount base. The screw holes are where the blower's ear holes are, the sketches carry no holes, the arms and the plate have the stock heights, the blower opening is clear, and the mount unites with a duct into one body."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import trimesh
from helpers import *  # noqa: F403  (it sets the paths)
from shapely.geometry import Polygon, box

# the mount holes as recorded in data/NOTES.md (assembly frame, measured on the stock mount: independent of the numbers in mount_cq.py)
RECORDED_HOLES = ((319.1, -203.3, 504.7), (284.4, -203.3, 504.7), (284.4, -217.9, 473.2))
HOLE_Z = 17.5  # the height of the plate at which the recorded holes were measured


def _loops(mesh, z):
    """the closed outlines of the mesh's cross-section at height z, as polygons in x, y"""
    section = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    return [Polygon(path[:, :2]) for path in section.discrete]


class TestMountCq(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import mount_cq

        cls.mc = mount_cq
        cls.spec = mount_cq.FanMount()
        cls.local = mount_cq.mesh(cls.spec)

    def test_one_watertight_body_with_the_stock_extent(self):
        self.assertTrue(self.local.is_watertight)
        self.assertEqual(len(self.local.split(only_watertight=False)), 1)
        low, high = self.local.bounds
        s = self.spec
        np.testing.assert_allclose(low[2], s.z_arm_end, atol=0.01)
        np.testing.assert_allclose(high[2], s.z_top, atol=0.01)
        np.testing.assert_allclose(low[1], s.cut_y - s.join_overlap, atol=0.01)

    def test_the_screw_holes_are_where_the_recorded_mount_holes_are(self):
        rotation, shift = self.mc.assembly_frame()
        for hole, recorded in zip(self.spec.holes, RECORDED_HOLES, strict=True):
            placed = rotation @ np.array([hole.x, hole.y, HOLE_Z]) + shift
            np.testing.assert_allclose(placed, recorded, atol=0.1)

    def test_the_holes_are_cut_through_the_plate_with_their_diameters(self):
        holes = [Polygon(ring.exterior) for polygon in _loops(self.local, 18.0) for ring in [polygon]]
        inner = [p for p in holes if p.area < 20]
        self.assertEqual(len(inner), 3)
        for hole, found in zip(
            self.spec.holes, sorted(inner, key=lambda p: (p.centroid.y < 0, p.centroid.x)), strict=True
        ):
            np.testing.assert_allclose(found.centroid.coords[0], (hole.x, hole.y), atol=0.05)
            np.testing.assert_allclose(2 * np.sqrt(found.area / np.pi), hole.diameter, atol=0.1)

    def test_the_sketches_have_no_screw_holes(self):
        """the frame and the arms are drawn solid; the holes are cut afterwards through everything"""
        frame = self.mc.plate_sketches(self.spec).val()
        arms = self.mc.arm_sketches(self.spec).val()
        for solid, z in ((frame, 18.0), (arms, 6.0)):
            mesh = trimesh.Trimesh(
                *[
                    np.array(v)
                    for v in ([(p.x, p.y, p.z) for p in solid.tessellate(0.02, 0.1)[0]], solid.tessellate(0.02, 0.1)[1])
                ]
            )
            for polygon in _loops(mesh, z):
                self.assertEqual(len(polygon.interiors), 0)

    def test_two_arms_below_the_plate_and_one_plate_above(self):
        arms = _loops(self.local, self.spec.z_arm_end + 5.0)
        self.assertEqual(len(arms), 2)
        for arm in arms:
            self.assertAlmostEqual(arm.area, 51.0, delta=2.0)  # the stock arms, about 8 mm wide and 8 mm long
        plate = _loops(self.local, 18.0)
        self.assertEqual(len([p for p in plate if p.area > 100]), 1)

    def test_the_blower_opening_is_clear(self):
        import mount_compare

        cylinder = mount_compare.opening_cylinder(self.spec)
        shared = mount_compare.shared_volume(self.mc.to_assembly(self.local), cylinder)
        self.assertLess(shared, 0.05)

    def test_the_assembly_frame_is_a_rigid_move(self):
        moved = self.mc.to_assembly(self.local)
        self.assertAlmostEqual(abs(moved.volume), abs(self.local.volume), delta=0.5)

    def test_the_join_overlap_moves_only_the_leg_ends(self):
        plain = self.mc.mesh(self.mc.FanMount(join_overlap=0.0, corner_radius=0.0))
        longer = self.mc.mesh(self.mc.FanMount(join_overlap=1.0, corner_radius=0.0))
        self.assertAlmostEqual(plain.bounds[0][1], self.spec.cut_y, places=2)
        self.assertAlmostEqual(longer.bounds[0][1], self.spec.cut_y - 1.0, places=2)
        np.testing.assert_allclose(plain.bounds[1], longer.bounds[1], atol=0.01)
        self.assertGreater(longer.volume, plain.volume)

    @staticmethod
    def _sharpest_turn_below(mesh, y_limit):
        """the largest direction change (degrees) between consecutive segments of the plate's outer outline, at vertices below y_limit"""
        outline = max(_loops(mesh, 18.0), key=lambda p: p.area).exterior.coords
        points = np.array(outline)[:-1]
        before, after = points - np.roll(points, 1, axis=0), np.roll(points, -1, axis=0) - points
        cosine = (before * after).sum(axis=1) / (np.linalg.norm(before, axis=1) * np.linalg.norm(after, axis=1))
        turn = np.degrees(np.arccos(np.clip(cosine, -1, 1)))
        return float(turn[points[:, 1] < y_limit].max())

    def test_the_corners_are_rounded_except_the_ears(self):
        sharp = self.mc.mesh(self.mc.FanMount(corner_radius=0.0))
        round_ = self.mc.mesh(self.mc.FanMount(corner_radius=1.0))
        below_ears = self.spec.ear_bottom_y - 1.0
        self.assertGreater(self._sharpest_turn_below(sharp, below_ears), 60.0)
        self.assertLess(self._sharpest_turn_below(round_, below_ears), 45.0)
        # above that line (the ears) the plate is exactly as drawn, and so are the arms
        for z in (18.0, 6.0):
            area_sharp = sum(
                p.intersection(box(-60, self.spec.ear_bottom_y + 0.5, 60, 60)).area for p in _loops(sharp, z)
            )
            area_round = sum(
                p.intersection(box(-60, self.spec.ear_bottom_y + 0.5, 60, 60)).area for p in _loops(round_, z)
            )
            self.assertAlmostEqual(area_sharp, area_round, delta=0.05)


if __name__ == "__main__":
    unittest.main()
