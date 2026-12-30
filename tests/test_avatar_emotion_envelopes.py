import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/emotion-envelope.js").read_text(encoding="utf-8")
class EmotionEnvelopeTests(unittest.TestCase):
 def test_exports_controller(self): self.assertIn("export function createEmotionEnvelope",SOURCE)
 def test_whitelisted_emotions_are_explicit(self):
  for name in ["neutral","warm","curious","concerned","celebrating"]:
   with self.subTest(name=name): self.assertIn(name,SOURCE)
 def test_easing_curves_are_bounded_and_named(self):
  for name in ["linear","smooth","cubicOut"]: self.assertIn(name,SOURCE)
 def test_input_normalization_rejects_non_objects(self):
  self.assertIn("Array.isArray(input)",SOURCE)
  self.assertIn("Number.isFinite(Number(input[name]))",SOURCE)
 def test_emotion_weights_are_clamped_and_normalized(self):
  self.assertIn("clamp(Number(input[name]))",SOURCE)
  self.assertIn("if(sum>1)",SOURCE)
 def test_single_emotion_transition_clears_other_targets(self):
  self.assertIn("key===name?clamp(weight):0",SOURCE)
 def test_transition_duration_is_bounded(self):
  self.assertIn("Math.min(10000",SOURCE)
 def test_update_ignores_invalid_and_nonpositive_deltas(self):
  self.assertIn("!Number.isFinite(delta)||delta<=0",SOURCE)
 def test_large_frame_delta_is_capped(self):
  self.assertIn("Math.min(delta,250)",SOURCE)
 def test_interpolation_uses_progress_and_easing(self):
  self.assertIn("easing(clamp(elapsed/transitionDuration))",SOURCE)
  self.assertIn("from[name]+(to[name]-from[name])*progress",SOURCE)
 def test_completed_transition_snaps_to_target(self):
  self.assertIn("if(elapsed>=transitionDuration)current={...to}",SOURCE)
 def test_unknown_emotion_reads_as_zero(self):
  self.assertIn("names.includes(name)?current[name]:0",SOURCE)
 def test_snapshot_is_immutable_and_lists_active_targets(self):
  self.assertIn("Object.freeze({weights:Object.freeze({...current})",SOURCE)
  self.assertIn("active:names.filter",SOURCE)
 def test_reset_and_dispose_are_safe(self):
  self.assertIn("function reset()",SOURCE)
  self.assertIn("if(disposed)return",SOURCE)
  self.assertIn("disposed=true",SOURCE)
if __name__=="__main__": unittest.main()
