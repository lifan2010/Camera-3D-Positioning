import math
import unittest

from camera_3d_positioning.geometry import triangulate_rays, yaw_pitch_from_vector
from camera_3d_positioning.models import Camera, Detection, Intrinsic
from camera_3d_positioning.pipeline import PositioningPipeline
from main import parse_vec3


class TestGeometry(unittest.TestCase):
    def test_yaw_pitch(self):
        yaw, pitch, dist = yaw_pitch_from_vector([1.0, 1.0, 1.0])
        self.assertAlmostEqual(yaw, 45.0, places=5)
        self.assertGreater(pitch, 30.0)
        self.assertAlmostEqual(dist, math.sqrt(3), places=5)

    def test_triangulate(self):
        p = triangulate_rays(
            [[0.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
            [[1.0, 0.0, 0.0], [1.0, -1.0, 0.0]],
        )
        self.assertAlmostEqual(p[0], 1.0, places=3)


class TestPipeline(unittest.TestCase):
    def test_single_camera(self):
        cam = Camera(
            camera_id="c1",
            position=[0.0, 0.0, 2.0],
            rotation_wc=[[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            intrinsic=Intrinsic(fx=1000.0, fy=1000.0, cx=640.0, cy=360.0),
            detections=[Detection(label="person", confidence=0.9, bbox_xyxy=[580, 180, 700, 860], target_id="t-001")],
        )
        out = PositioningPipeline().run([cam], [0.0, 0.0, 1.0])
        self.assertEqual(out["recognized_targets"][0]["label"], "person")
        self.assertEqual(out["recognized_targets"][0]["target_id"], "t-001")
        self.assertIn("c1", out["recognized_targets"][0]["bboxes_by_camera"])
        self.assertIn("yaw_deg", out["gimbal_commands"][0])

    def test_demo_detector_with_image_like_input(self):
        class FakeImage:
            shape = (720, 1280, 3)

        cam = Camera(
            camera_id="c1",
            position=[0.0, 0.0, 2.0],
            rotation_wc=[[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            intrinsic=Intrinsic(fx=1000.0, fy=1000.0, cx=640.0, cy=360.0),
            detections=None,
        )
        out = PositioningPipeline().run([cam], [0.0, 0.0, 1.0], camera_images={"c1": FakeImage()})
        self.assertEqual(len(out["recognized_targets"]), 1)


class TestCliHelpers(unittest.TestCase):
    def test_parse_vec3(self):
        self.assertEqual(parse_vec3("1,2,3"), [1.0, 2.0, 3.0])


if __name__ == "__main__":
    unittest.main()
