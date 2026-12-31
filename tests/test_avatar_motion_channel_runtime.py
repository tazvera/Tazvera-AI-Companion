import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
POSE=(ROOT/"static/face/pose-layer.js").read_text(encoding="utf-8")
CHANNELS=(ROOT/"static/face/motion-channels.js").read_text(encoding="utf-8")
GAZE=(ROOT/"static/face/gaze.js").read_text(encoding="utf-8")
POSTURE=(ROOT/"static/face/posture.js").read_text(encoding="utf-8")
PRESENCE=(ROOT/"static/face/presence.js").read_text(encoding="utf-8")
SOURCE=PRESENCE
GESTURES=(ROOT/"static/face/gestures.js").read_text(encoding="utf-8")
SOURCE=PRESENCE
class AvatarMotionChannelRuntimeTests(unittest.TestCase):
 def test_pose_layer_owns_motion_channel_arbiter(self): self.assertIn("import {createMotionChannels}",POSE);self.assertIn("createMotionChannels({maxChannels:24})",POSE)
 def test_frame_boundary_clears_channel_contributions(self): self.assertIn("channels.beginFrame()",POSE)
 def test_pose_layer_exposes_named_channel_controls(self):
  for token in ["function addChannel(","function removeChannel(","function clearChannels("]: self.assertIn(token,POSE)
 def test_apply_composes_channel_offsets_with_mixer_base_and_legacy_offsets(self):
  self.assertIn("channels.compose()",POSE)
  self.assertIn("entry.base[axis] + entry.offsets[axis] + (contribution?contribution.value:0)",POSE)
 def test_gaze_uses_highest_priority_channel(self): self.assertIn("addChannel('gaze'",GAZE);self.assertIn("1,20)",GAZE)
 def test_posture_uses_its_own_channel(self): self.assertIn("addChannel('posture'",POSTURE);self.assertIn("1,5)",POSTURE)
 def test_presence_uses_low_priority_secondary_channel(self): self.assertIn("addChannel('presence'",PRESENCE);self.assertIn("1,2)",PRESENCE)
 def test_gestures_use_separate_priority_channel(self): self.assertIn("addChannel('gesture'",GESTURES);self.assertIn("1,8)",GESTURES)
 def test_channel_arbitration_prefers_higher_priority(self): self.assertIn("entry.priority>existing.priority",CHANNELS)
 def test_equal_priority_channels_blend_by_weight(self): self.assertIn("entry.priority===existing.priority",CHANNELS)
 def test_channel_values_and_weights_are_bounded(self):
  self.assertIn("clamp(v,-Math.PI,Math.PI)",CHANNELS);self.assertIn("clamp(weight,0,1)",CHANNELS)
 def test_pose_layer_disposes_arbiter(self): self.assertIn("channels.dispose()",POSE)
if __name__=="__main__":unittest.main()


class AvatarPresenceMicroMotionTests(unittest.TestCase):
 def test_breath_signal_drives_spine_flexion_channel(self):
  self.assertIn("const breath = Math.sin(elapsed * 1.05) * 0.012",SOURCE)
  self.assertIn("const breathOffset = breath * 0.4",SOURCE)
  self.assertIn("poseLayer.addChannel('presence',spine,'x',breathOffset,1,2)",SOURCE)
 def test_listening_nod_drives_neck_channel(self):
  self.assertIn("const nod = state.listening ? Math.sin(elapsed * 2.1) * 0.018 : 0",SOURCE)
  self.assertIn("poseLayer.addChannel('presence',neck,'x',nod*.35,1,2)",SOURCE)
 def test_micro_motion_remains_low_priority_and_bounded(self):
  self.assertIn("addChannel('presence',neck,'x',nod*.35,1,2)",SOURCE)
  self.assertIn("addChannel('presence',spine,'x',breathOffset,1,2)",SOURCE)
 def test_presence_teardown_removes_all_presence_contributions(self):
  self.assertIn("poseLayer.removeChannel('presence')",SOURCE)
