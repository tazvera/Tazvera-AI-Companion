import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CONTROLS=(ROOT/"static/face/avatar-controls.js").read_text(encoding="utf-8")
GAZE=(ROOT/"static/face/gaze.js").read_text(encoding="utf-8")
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
class AvatarAccessibleControlsTests(unittest.TestCase):
 def test_controls_are_semantically_grouped_and_named(self):
  self.assertIn('setAttribute("role","group")',CONTROLS)
  self.assertIn('setAttribute("aria-label","Avatar controls")',CONTROLS)
 def test_pause_button_exposes_toggle_state(self):
  self.assertIn('setAttribute("aria-pressed",String(paused))',CONTROLS)
  self.assertIn("onPauseChange(paused)",CONTROLS)
 def test_gaze_recenter_is_a_public_control(self):
  self.assertIn("recenter(){targetX=targetY=currentX=currentY=0",GAZE)
  self.assertIn("onRecenter(){if(gaze)gaze.recenter()}",INDEX)
 def test_controls_support_keyboard_focus_and_mobile_layout(self):
  self.assertIn(":focus-visible",CONTROLS)
  self.assertIn("@media(max-width:480px)",CONTROLS)
 def test_pause_prevents_avatar_simulation_time_advancing(self):
  self.assertIn("userPaused?0:motion.getDelta(timer.getDelta())",INDEX)
 def test_teardown_removes_controls_and_event_listeners(self):
  self.assertIn("removeEventListener",CONTROLS)
  self.assertIn("avatarControls.dispose()",INDEX)
if __name__=="__main__":unittest.main()
