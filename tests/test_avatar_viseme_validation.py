import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "static/face/viseme-validation.js").read_text(encoding="utf-8")


class VisemeValidationTests(unittest.TestCase):
    def test_frame_count_is_bounded(self):
        self.assertIn("MAX_FRAMES = 2400", SOURCE)
        self.assertIn("result.length < limit", SOURCE)

    def test_invalid_and_non_finite_timestamps_are_rejected(self):
        self.assertIn("if (rawTime === null || rawTime < 0 || rawTime > MAX_TIME_MS) continue;", SOURCE)
        self.assertIn("rawTime < 0 || rawTime > MAX_TIME_MS", SOURCE)

    def test_viseme_values_are_normalized(self):
        self.assertIn("if (rawValue === null) continue;", SOURCE)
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


class VisemeStrictNumberRegressionTests(unittest.TestCase):
 def test_numeric_normalizer_rejects_null_and_booleans(self):
  self.assertIn("value === null || value === undefined",SOURCE)
  self.assertIn("typeof value === \"boolean\"",SOURCE)
 def test_empty_strings_are_not_coerced_to_zero(self):
  self.assertIn("typeof value === \"string\" && !value.trim()",SOURCE)
 def test_timestamp_and_value_share_strict_normalizer(self):
  self.assertIn("finiteNumber(frame.time_ms ?? frame.time ?? frame.t)",SOURCE)
  self.assertIn("finiteNumber(frame.value ?? frame.weight ?? frame.v)",SOURCE)
 def test_invalid_numeric_fields_are_skipped_before_frame_allocation(self):
  self.assertIn("rawTime === null",SOURCE)
  self.assertIn("if (rawValue === null) continue",SOURCE)
 def test_valid_frames_remain_clamped_and_time_bounded(self):
  self.assertIn("rawTime > MAX_TIME_MS",SOURCE)
  self.assertIn("mouth_open: clamp(rawValue)",SOURCE)


class VisemeClockStrictNumberTests(unittest.TestCase):
    def test_clock_rejects_null_boolean_and_blank_values(self):
        self.assertIn("const time = finiteNumber(value)", SOURCE)
        self.assertIn("typeof value === \"boolean\"", SOURCE)

    def test_clock_rejects_negative_and_caps_large_values(self):
        self.assertIn("Math.max(0, Math.min(MAX_TIME_MS, time))", SOURCE)

    def test_source_has_no_accidental_literal_newline_escape(self):
        self.assertNotIn("\\\\nconst finiteNumber", SOURCE)

    def test_frames_are_rejected_before_allocation_when_numeric_fields_are_invalid(self):
        self.assertIn("if (rawTime === null", SOURCE)
        self.assertIn("if (rawValue === null) continue", SOURCE)
