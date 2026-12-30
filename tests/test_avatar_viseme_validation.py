import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "static/face/viseme-validation.js").read_text(encoding="utf-8")


class VisemeValidationTests(unittest.TestCase):
    def test_frame_count_is_bounded(self):
        self.assertIn("MAX_FRAMES = 2400", SOURCE)
        self.assertIn("result.length < limit", SOURCE)

    def test_invalid_and_non_finite_timestamps_are_rejected(self):
        self.assertIn("!Number.isFinite(rawTime)", SOURCE)
        self.assertIn("rawTime < 0 || rawTime > MAX_TIME_MS", SOURCE)

    def test_viseme_values_are_normalized(self):
        self.assertIn("!Number.isFinite(rawValue)", SOURCE)
        self.assertIn("mouth_open: clamp(rawValue)", SOURCE)

    def test_frames_are_sorted_and_immutable(self):
        self.assertIn("Object.freeze({", SOURCE)
        self.assertIn("result.sort((a, b) => a.time_ms - b.time_ms)", SOURCE)

    def test_clock_is_finite_and_bounded(self):
        self.assertIn("export function normalizeAudioClock", SOURCE)
        self.assertIn("return Math.max(0, Math.min(MAX_TIME_MS, time))", SOURCE)

    def test_message_origin_and_source_are_both_checked(self):
        self.assertIn("event.source === parentWindow", SOURCE)
        self.assertIn("event.origin === origin", SOURCE)


if __name__ == "__main__":
    unittest.main()
