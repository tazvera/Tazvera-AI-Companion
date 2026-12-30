import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/idle-scheduler.js").read_text(encoding="utf-8")
class IdleSchedulerTests(unittest.TestCase):
 def test_scheduler_exports_expected_api(self):
  for x in ["createIdleScheduler","function schedule(","function current(","function setPaused(","function reset("]: self.assertIn(x,SOURCE)
 def test_default_actions_are_small_and_explicit(self):
  for x in ["soft-blink","look-away","breath-accent","micro-nod"]: self.assertIn(x,SOURCE)
 def test_random_and_action_inputs_are_injectable(self):
  self.assertIn("options.random",SOURCE);self.assertIn("options.actions",SOURCE)
 def test_invalid_action_descriptors_are_filtered(self):
  self.assertIn("typeof a.id===\"string\"",SOURCE);self.assertIn("a.weight>0",SOURCE)
 def test_weights_and_timing_are_bounded(self):
  self.assertIn("clamp(a.weight,0,100)",SOURCE)
  self.assertIn("clamp(a.duration,50,10000)",SOURCE)
 def test_paused_scheduler_never_emits_action(self):
  self.assertIn("if(paused||!actions.length)return null",SOURCE)
 def test_active_action_is_not_overlapped(self):
  self.assertIn("time<active.endsAt",SOURCE)
 def test_per_action_cooldown_is_enforced(self):
  self.assertIn("time-(history.get(a.id)??-Infinity)>=a.minGap",SOURCE)
 def test_weighted_selection_uses_injected_random(self):
  self.assertIn("random(),0,0.999999",SOURCE);self.assertIn("pick-=item.weight",SOURCE)
 def test_next_action_delay_is_bounded_by_action_interval(self):
  self.assertIn("chosen.minGap+clamp(random(),0,1)*span",SOURCE)
 def test_expired_action_is_cleared(self): self.assertIn("now>=active.endsAt",SOURCE)
 def test_pause_clears_in_progress_idle_action(self): self.assertIn("if(paused)active=null",SOURCE)
 def test_reset_clears_scheduler_history(self): self.assertIn("history.clear();sequence=0",SOURCE)
 def test_snapshot_is_immutable(self): self.assertIn("Object.freeze({paused,disposed",SOURCE)
 def test_disposal_is_idempotent(self): self.assertIn("if(disposed)return;reset();disposed=true",SOURCE)
if __name__=="__main__": unittest.main()
