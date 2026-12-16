import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import academy


class AcademyTest(unittest.TestCase):
    def test_verified_candidate(self):
        for seed in (0, 42, 12345):
            report = academy.run(seed)
            self.assertEqual((report["tested"], report["passed"]), (94, 94))
            self.assertEqual((report["negative"], report["rejected"]), (10, 10))
            self.assertEqual(report["steps"], ["left", "x", "right", "="])
            self.assertTrue(report["candidate"])
            self.assertFalse(report["autoAct"])

    def test_ambiguous_demo(self):
        with self.assertRaises(ValueError):
            academy.infer([(1, 1, list("1x1=")), (2, 2, list("2x2="))])

    def test_wrong_demo(self):
        with self.assertRaises(ValueError):
            academy.infer([(1, 2, list("1x2=")), (6, 3, list("6x4="))])

    def test_failure_blocks_promotion(self):
        with patch("academy.locate_keys", return_value={}):
            self.assertFalse(academy.run(12)["candidate"])

    def test_only_checked_teacher_proposals(self):
        for x, auto, expected in [(244, False, "accepted"), (20, False, "rejected"),
                                  (244, True, "rejected")]:
            def teacher(frames, history, task):
                self.assertEqual(frames[0].shape, (396, 312, 4))
                return dict(x=x, y=184, gesture="move", autoAct=auto, status="in_progress")
            report = academy.run(1, teacher)
            self.assertEqual(report["teacher"], expected)
            self.assertFalse(report["autoAct"])


if __name__ == "__main__":
    unittest.main()
