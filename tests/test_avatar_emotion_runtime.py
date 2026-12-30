import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"static/face/expressions.js").read_text(encoding="utf-8")
ENVELOPE=(ROOT/"static/face/emotion-envelope.js").read_text(encoding="utf-8")
class AvatarEmotionRuntimeTests(unittest.TestCase):
 def test_expression_controller_imports_shared_envelope(self): self.assertIn("import {createEmotionEnvelope}",SOURCE)
 def test_runtime_creates_one_envelope_and_initializes_neutral(self):
  self.assertIn("createEmotionEnvelope({durationMs:420,easing:'smooth'})",SOURCE)
  self.assertIn("envelope.setEmotion('neutral',1,0)",SOURCE)
 def test_public_emotion_input_stays_allowlisted(self):
  self.assertIn("normalizeEmotionName(name)",SOURCE)
  self.assertIn("return envelope.setEmotion",SOURCE)
 def test_envelope_advances_in_milliseconds_from_seconds_delta(self):
  self.assertIn("envelope.update(safeDt*1000)",SOURCE)
 def test_emotion_weights_drive_existing_smile_and_brow_morphs(self):
  self.assertIn("PRESETS[name][key]*envelope.get(name)",SOURCE)
  self.assertIn("morphController.set('emotion',morph,normalized)",SOURCE)
 def test_invalid_frame_delta_is_clamped_before_envelope_update(self):
  self.assertIn("Number.isFinite(dt)?clamp(dt,0,.05):0",SOURCE)
 def test_emotion_morphs_remain_bounded(self): self.assertIn("clamp(values[key],0,1)",SOURCE)
 def test_disposal_clears_envelope_and_morph_ownership(self):
  self.assertIn("envelope.dispose()",SOURCE)
  self.assertIn("morphController.clear('emotion')",SOURCE)
 def test_envelope_normalizes_competing_emotion_weights(self):
  self.assertIn("if(sum>1)",ENVELOPE)
 def test_envelope_caps_transition_time(self): self.assertIn("Math.min(10000",ENVELOPE)
if __name__=="__main__":unittest.main()
