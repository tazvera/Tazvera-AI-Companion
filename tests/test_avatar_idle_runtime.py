import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
SCHED=(ROOT/"static/face/idle-scheduler.js").read_text(encoding="utf-8")
class AvatarIdleRuntimeTests(unittest.TestCase):
 def test_runtime_imports_and_configures_scheduler(self):
  self.assertIn("import {createIdleScheduler}",INDEX)
  self.assertIn("createIdleScheduler({actions:",INDEX)
 def test_idle_actions_are_limited_to_supported_runtime_behaviours(self):
  self.assertIn("id:'soft-blink'",INDEX);self.assertIn("id:'look-away'",INDEX)
  self.assertIn("idleEvent.id==='soft-blink'",INDEX);self.assertIn("idleEvent.id==='look-away'",INDEX)
 def test_idle_blink_uses_existing_blink_envelope(self):
  self.assertIn("blinkStart=t;blinkEnd=t+.16",INDEX)
  self.assertIn("blinkEase",INDEX)
 def test_look_away_uses_low_priority_expiring_gaze_target(self):
  self.assertIn("gaze.setTarget('idle-look-away'",INDEX)
  self.assertIn("idleEvent.duration",INDEX)
 def test_expired_look_away_target_is_removed(self):
  self.assertIn("idleScheduler.current(now_)",INDEX)
  self.assertIn("gaze.removeTarget('idle-look-away')",INDEX)
 def test_random_blink_timer_is_removed(self):
  self.assertNotIn("nextBlink",INDEX)
 def test_scheduler_runs_inside_active_render_path(self):
  self.assertIn("idleScheduler.schedule(now_)",INDEX)
  self.assertIn("if(contextLost||document.hidden)return;if(now_-last<41)",INDEX)
 def test_scheduler_is_disposed_on_pagehide(self): self.assertIn("idleScheduler.dispose()",INDEX)
 def test_scheduler_prevents_overlapping_actions(self): self.assertIn("time<active.endsAt",SCHED)
 def test_scheduler_enforces_per_action_cooldowns(self): self.assertIn("history.get(a.id)",SCHED)
 def test_scheduler_pause_and_disposal_are_safe(self):
  self.assertIn("if(paused||!actions.length)return null",SCHED)
  self.assertIn("disposed=true;paused=true",SCHED)
if __name__=="__main__":unittest.main()
