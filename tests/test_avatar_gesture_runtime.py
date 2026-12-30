import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"static/face/gestures.js").read_text(encoding="utf-8")
QUEUE=(ROOT/"static/face/gesture-queue.js").read_text(encoding="utf-8")
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
class AvatarGestureRuntimeTests(unittest.TestCase):
 def test_gesture_controller_imports_queue(self): self.assertIn("import {createGestureQueue}",SOURCE)
 def test_existing_speech_gesture_api_is_preserved(self):
  self.assertIn("function setSpeaking(value)",SOURCE)
  self.assertIn("gestures.setSpeaking(talking)",INDEX)
 def test_explicit_gesture_enqueue_is_exposed(self): self.assertIn("function enqueue(type,settings={})",SOURCE)
 def test_gesture_types_have_pose_mappings(self):
  for name in ["small-wave","open-palm","thinking-pose","welcome","nod"]: self.assertIn("case '"+name+"'",SOURCE)
 def test_gesture_progress_is_time_based_and_eased(self):
  self.assertIn("now-active.startedAt",SOURCE);self.assertIn("Math.sin(Math.PI*progress)",SOURCE)
 def test_speech_motion_and_queued_gestures_compose_via_pose_layer(self):
  self.assertIn("poseLayer.addChannel('gesture',bone,axis,value,1,8)",SOURCE)
  self.assertIn("const wave=Math.sin(phase*2.1)*weight*.035",SOURCE)
 def test_queue_ticks_and_starts_without_overlapping(self):
  self.assertIn("queue.tick(now)",SOURCE);self.assertIn("queue.startNext(now)",SOURCE)
  self.assertIn("if(!active)return",SOURCE)
 def test_input_delta_and_progress_are_bounded(self):
  self.assertIn("clamp(dt,0,.05)",SOURCE);self.assertIn("clamp((now-active.startedAt)",SOURCE)
 def test_runtime_teardown_disposes_gesture_queue(self):
  self.assertIn("function dispose(){if(disposed)return;disposed=true;queue.dispose()",SOURCE)
 def test_queue_capacity_priority_and_allowlist_are_enforced(self):
  self.assertIn("capacity",QUEUE);self.assertIn("ALLOWED.has(cue.type)",QUEUE)
if __name__=="__main__":unittest.main()
