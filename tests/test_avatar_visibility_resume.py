import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/index.html").read_text(encoding="utf-8")
class AvatarVisibilityResumeTests(unittest.TestCase):
 def test_visibility_listener_is_registered(self):
  self.assertIn("runtimeLifecycle.listen(document,'visibilitychange',onVisibilityChange)",SOURCE)
 def test_clock_is_stopped_when_hidden(self):
  self.assertIn("if(wasHidden){timer.stop();}",SOURCE)
 def test_clock_restarts_and_skips_first_resume_frame(self):
  self.assertIn("if(wasHidden){wasHidden=false;timer.start();return;}",SOURCE)
 def test_visibility_listener_is_removed_on_pagehide(self):
  self.assertIn("runtimeLifecycle.listen(window,'pagehide',()=>runtimeLifecycle.dispose()",SOURCE)
if __name__=="__main__": unittest.main()
