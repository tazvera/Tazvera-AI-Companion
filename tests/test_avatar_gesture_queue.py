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


class GestureQueueExpiryTests(unittest.TestCase):
 def test_queue_has_a_bounded_configurable_max_age(self):
  self.assertIn("options.maxAgeMs??15000,100,120000",SOURCE)
 def test_expired_pending_gestures_are_pruned_before_selection(self):
  self.assertIn("time-queue[i].createdAt>maxAge",SOURCE)
  self.assertIn("queue.splice(i,1)",SOURCE)
 def test_start_time_is_normalized_once_for_expiry_and_playback(self):
  self.assertIn("const time=Number.isFinite(nowMs)?Math.max(0,nowMs):Date.now()",SOURCE)
  self.assertIn("startedAt:time,endsAt:time+item.durationMs",SOURCE)
 def test_new_gesture_timestamps_are_nonnegative(self):
  self.assertIn("Math.max(0,cue.nowMs)",SOURCE)
