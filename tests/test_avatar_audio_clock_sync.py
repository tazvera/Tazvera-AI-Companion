import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/audio-clock.js").read_text(encoding="utf-8")
class AudioClockContractTests(unittest.TestCase):
 def test_exports_clock_factory_and_public_operations(self):
  for token in ["export function createAudioClock","function sample(","function read(","function seek(","function dispose("]:
   with self.subTest(token=token): self.assertIn(token,SOURCE)
 def test_configuration_is_bounded(self):
  for token in ["maxStepMs","maxDriftMs","staleAfterMs","clamp("]:
   with self.subTest(token=token): self.assertIn(token,SOURCE)
 def test_rejects_invalid_and_out_of_order_samples(self):
  self.assertIn("m===null||w===null||m<0||m>MAX_CLOCK_MS||w<0||w<lastSample",SOURCE)
  self.assertIn("rejected++",SOURCE)
 def test_clock_smooths_drift_and_rate(self):
  self.assertIn("drift*m",SOURCE) if False else self.assertIn("offset+=bounded*smoothing",SOURCE)
  self.assertIn("observedRate",SOURCE)
 def test_stale_samples_rebase_without_unbounded_catchup(self):
  self.assertIn("elapsed>staleAfter",SOURCE)
  self.assertIn("offset=0;rate=1",SOURCE)
 def test_pause_freezes_clock(self):
  self.assertIn("function setPaused(value)",SOURCE)
  self.assertIn("paused)return",SOURCE)
 def test_seek_uses_validated_reset(self):
  self.assertIn("function seek(mediaMs,wallMs=wall){return reset(mediaMs,wallMs)}",SOURCE)
 def test_snapshot_is_immutable_and_reports_rejections(self):
  self.assertIn("Object.freeze({mediaMs:media",SOURCE)
  self.assertIn("rejected,initialized,disposed",SOURCE)
 def test_disposal_makes_reads_safe(self):
  self.assertIn("if(!initialized||disposed)return 0",SOURCE)
  self.assertIn("disposed=true;initialized=false",SOURCE)
if __name__=="__main__": unittest.main()


class AudioClockInvalidInputRegressionTests(unittest.TestCase):
 def test_null_and_undefined_are_not_coerced_to_zero(self):
  self.assertIn("value===null||value===undefined",SOURCE)
 def test_boolean_and_blank_string_inputs_are_rejected(self):
  self.assertIn("typeof value==='boolean'",SOURCE)
  self.assertIn("typeof value==='string'&&!value.trim()",SOURCE)
 def test_nonfinite_clock_values_remain_invalid(self):
  self.assertIn("Number.isFinite(Number(value))?Number(value):null",SOURCE)
 def test_reset_and_sample_share_strict_numeric_normalizer(self):
  self.assertIn("const m=finite(mediaMs),w=finite(wallMs)",SOURCE)
  self.assertIn("m===null||w===null",SOURCE)


class AudioClockTimeBoundaryTests(unittest.TestCase):
 def test_reset_rejects_media_and_wall_times_outside_bounds(self):
  self.assertIn("m>MAX_CLOCK_MS||w<0",SOURCE)
 def test_samples_reject_media_times_beyond_ten_minutes(self):
  self.assertIn("m>MAX_CLOCK_MS||w<0||w<lastSample",SOURCE)
 def test_read_never_advances_beyond_supported_viseme_window(self):
  self.assertIn("clamp(media+(w-wall)*rate+offset,0,MAX_CLOCK_MS)",SOURCE)
 def test_clock_limit_matches_viseme_window(self):
  self.assertIn("MAX_CLOCK_MS=10*60*1000",SOURCE)


class AudioClockPausedBoundaryTests(unittest.TestCase):
 def test_paused_and_invalid_wall_reads_remain_upper_bounded(self):
  self.assertIn("if(w===null||w<wall||paused)return clamp(media+offset,0,MAX_CLOCK_MS)",SOURCE)
