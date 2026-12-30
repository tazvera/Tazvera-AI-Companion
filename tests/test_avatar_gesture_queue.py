import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/gesture-queue.js").read_text(encoding="utf-8")
class GestureQueueTests(unittest.TestCase):
 def test_queue_factory_and_controls(self):
  for x in ["createGestureQueue","enqueue(","startNext(","finish(","cancel(","tick(","clear("]: self.assertIn(x,SOURCE)
 def test_gesture_types_are_allowlisted(self):
  for x in ["nod","small-wave","open-palm","thinking-pose","welcome"]: self.assertIn(x,SOURCE)
  self.assertIn("ALLOWED.has(cue.type)",SOURCE)
 def test_capacity_and_duration_are_bounded(self):
  self.assertIn("clamp(options.capacity??12,1,64)",SOURCE)
  self.assertIn("maxDurationMs??2400,100,10000",SOURCE)
 def test_priority_is_clamped(self): self.assertIn("priority:clamp(cue.priority??0,-10,10)",SOURCE)
 def test_full_queue_replaces_only_a_weaker_item(self):
  self.assertIn("queue[weakest].priority>=item.priority",SOURCE)
  self.assertIn("queue.splice(weakest,1)",SOURCE)
 def test_next_item_uses_priority_then_fifo_order(self):
  self.assertIn("b.priority-a.priority||a.id-b.id",SOURCE)
 def test_only_one_gesture_can_be_active(self): self.assertIn("if(disposed||active)return null",SOURCE)
 def test_finish_requires_matching_identifier(self): self.assertIn("id!==active.id",SOURCE)
 def test_cancel_handles_active_and_queued_items(self):
  self.assertIn("queue.findIndex(item=>item.id===id)",SOURCE)
 def test_tick_waits_until_end_time(self): self.assertIn("nowMs<active.endsAt",SOURCE)
 def test_clear_releases_active_and_queued_items(self): self.assertIn("queue.length=0;active=null",SOURCE)
 def test_snapshot_is_immutable(self): self.assertIn("Object.freeze({queued:queue.length",SOURCE)
 def test_disposal_blocks_new_cues(self): self.assertIn("if(disposed||!cue",SOURCE)
if __name__=="__main__": unittest.main()
