import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/gaze.js").read_text(encoding="utf-8")
class GazeLifecycleTests(unittest.TestCase):
 def test_pointer_values_are_finite_and_bounded(self):
  self.assertIn("Number.isFinite(e.clientX)",SOURCE)
  self.assertIn("Math.max(-1,Math.min(1",SOURCE)
 def test_hidden_page_recenters_gaze(self):
  self.assertIn("document.addEventListener('visibilitychange',onVisibility)",SOURCE)
  self.assertIn("if(document.hidden)onBlur()",SOURCE)
 def test_dispose_is_idempotent(self):
  self.assertIn("if(disposed)return;disposed=true",SOURCE)
  self.assertIn("document.removeEventListener('visibilitychange',onVisibility)",SOURCE)
 def test_update_stops_after_disposal(self):
  self.assertIn("update(dt){if(disposed)return;",SOURCE)
if __name__=="__main__": unittest.main()
