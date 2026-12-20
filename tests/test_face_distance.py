import unittest
from services.face_service import FaceService


class SFaceDistanceTests(unittest.TestCase):
    def test_distance_normalizes_raw_feature_vectors(self):
        a = [10.0, 1.0, 0.0]
        b = [9.0, 2.0, 0.0]
        distance = FaceService.distance(a, b)
        self.assertLess(distance, 1.128)
        self.assertAlmostEqual(FaceService.distance(a, a), 0.0, places=6)


if __name__ == "__main__":
    unittest.main()
