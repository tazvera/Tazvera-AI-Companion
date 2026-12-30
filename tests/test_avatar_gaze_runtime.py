import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"static/face/gaze.js").read_text(encoding="utf-8")
TARGETS=(ROOT/"static/face/gaze-targets.js").read_text(encoding="utf-8")
class AvatarGazeRuntimeTests(unittest.TestCase):
 def test_gaze_controller_uses_target_registry(self): self.assertIn("import {createGazeTargets}",SOURCE);self.assertIn("createGazeTargets({maxTargets:8",SOURCE)
 def test_pointer_updates_create_short_lived_high_priority_target(self):
  self.assertIn("targets.set('pointer'",SOURCE)
  self.assertIn("priority:10,ttlMs:2200",SOURCE)
 def test_blur_removes_pointer_target(self): self.assertIn("targets.remove('pointer')",SOURCE)
 def test_public_api_accepts_external_named_targets(self):
  self.assertIn("setTarget(id,x,y,priority=0,ttlMs=5000)",SOURCE)
  self.assertIn("removeTarget(id)",SOURCE)
 def test_update_resolves_expired_priority_target_each_frame(self):
  self.assertIn("targets.resolve(performance.now())",SOURCE)
  self.assertIn("targetX=resolved.x;targetY=resolved.y",SOURCE)
 def test_recenter_clears_competing_targets(self): self.assertIn("targets.clear()",SOURCE)
 def test_smoothing_and_head_offsets_remain_bounded(self):
  self.assertIn("Math.min(.05,Math.max(0,dt))",SOURCE)
  self.assertIn("currentX*.065",SOURCE);self.assertIn("currentY*.04",SOURCE)
 def test_pose_layer_remains_the_head_rotation_owner(self):
  self.assertIn("poseLayer.addChannel('gaze',head,'y',yaw,1,20)",SOURCE)
  self.assertIn("poseLayer.addChannel('gaze',head,'x',pitch,1,20)",SOURCE)
 def test_disposal_releases_target_registry_and_global_listeners(self):
  self.assertIn("targets.dispose()",SOURCE)
  self.assertIn("removeEventListener('pointermove',onPointer)",SOURCE)
 def test_target_registry_has_expiry_and_capacity_bounds(self):
  self.assertIn("targets.size>=limit",TARGETS);self.assertIn("item.expiresAt<=now",TARGETS)
if __name__=="__main__":unittest.main()


class GazeFallbackDriftRegressionTests(unittest.TestCase):
 def test_head_base_rotation_is_captured_once(self):
  self.assertIn("baseHeadRotation={x:n.rotation.x,y:n.rotation.y,z:n.rotation.z}",SOURCE)
 def test_fallback_assigns_base_plus_current_offset(self):
  self.assertIn("head.rotation.y=baseHeadRotation.y+yaw",SOURCE)
  self.assertIn("head.rotation.x=baseHeadRotation.x+pitch",SOURCE)
  self.assertNotIn("head.rotation.y+=yaw",SOURCE)
  self.assertNotIn("head.rotation.x+=pitch",SOURCE)
 def test_disposal_restores_original_fallback_rotation(self):
  self.assertIn("head.rotation.x=baseHeadRotation.x",SOURCE)
  self.assertIn("head.rotation.y=baseHeadRotation.y",SOURCE)
  self.assertIn("head.rotation.z=baseHeadRotation.z",SOURCE)
 def test_pose_layer_remains_preferred_for_composition(self):
  self.assertIn("poseLayer.addChannel('gaze'",SOURCE)


class GazeBaseRotationCaptureTests(unittest.TestCase):
 def test_base_rotation_is_captured_with_head_bone(self):
  self.assertIn("baseHeadRotation={x:n.rotation.x,y:n.rotation.y,z:n.rotation.z}",SOURCE)
 def test_fallback_uses_captured_base_without_accumulation(self):
  self.assertIn("head.rotation.y=baseHeadRotation.y+yaw",SOURCE)
  self.assertIn("head.rotation.x=baseHeadRotation.x+pitch",SOURCE)
  self.assertNotIn("head.rotation.y+=yaw",SOURCE)
 def test_disposal_restores_captured_rotation(self):
  self.assertIn("head.rotation.z=baseHeadRotation.z",SOURCE)
