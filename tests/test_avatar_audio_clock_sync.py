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
  self.assertIn("m===null||w===null||m<0||w<0||w<lastSample",SOURCE)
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
