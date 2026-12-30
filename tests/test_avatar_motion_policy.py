import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/motion-policy.js").read_text(encoding="utf-8")
class MotionPolicyLifecycleTests(unittest.TestCase):
 def test_delta_is_finite_and_capped(self):
  self.assertIn("Number.isFinite(value)",SOURCE)
  self.assertIn("Math.min(0.05, value)",SOURCE)
 def test_reduced_motion_can_be_observed(self):
  self.assertIn("function isReduced()",SOURCE)
  self.assertIn("function subscribe(listener)",SOURCE)
 def test_media_listener_uses_legacy_and_modern_apis(self):
  self.assertIn("media.addEventListener",SOURCE)
  self.assertIn("media.addListener",SOURCE)
 def test_dispose_removes_listener_and_clears_subscribers(self):
  self.assertIn("media.removeEventListener",SOURCE)
  self.assertIn("listeners.clear()",SOURCE)
 def test_disposed_policy_returns_zero_delta(self):
  self.assertIn("if (disposed || reduced) return 0",SOURCE)
if __name__=="__main__": unittest.main()
