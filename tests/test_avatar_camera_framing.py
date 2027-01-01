import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/camera-framing.js").read_text(encoding="utf-8")
class CameraFramingTests(unittest.TestCase):
 def test_bounds_use_world_space_box(self):
  self.assertIn("new THREE.Box3().setFromObject(root)",SOURCE)
  self.assertIn("root.updateMatrixWorld(true)",SOURCE)
 def test_distance_accounts_for_both_fov_axes(self):
  self.assertIn("verticalDistance",SOURCE)
  self.assertIn("horizontalDistance",SOURCE)
  self.assertIn("Math.max(verticalDistance,horizontalDistance)",SOURCE)
 def test_camera_padding_and_distance_are_bounded(self):
  self.assertIn("clamp(options.padding,1.05,2.5)",SOURCE)
  self.assertIn("clamp(distance,.5,15)",SOURCE)
 def test_framing_updates_clip_planes_and_projection(self):
  self.assertIn("camera.near=",SOURCE)
  self.assertIn("camera.far=",SOURCE)
  self.assertIn("camera.updateProjectionMatrix()",SOURCE)
 def test_resize_framer_avoids_redundant_updates(self):
  self.assertIn("if(camera.aspect===lastAspect)return false",SOURCE)
  self.assertIn("function dispose()",SOURCE)
if __name__=="__main__":unittest.main()


class CameraFramerRetryTests(unittest.TestCase):
 def test_failed_frame_does_not_cache_aspect(self):
  self.assertIn("const framed=frameAvatarCamera(root,camera,THREE,options)",SOURCE)
  self.assertIn("if(framed)lastAspect=camera.aspect",SOURCE)
 def test_successful_frame_caches_aspect_to_avoid_redundant_work(self):
  self.assertIn("if(camera.aspect===lastAspect)return false",SOURCE)
  self.assertIn("if(framed)lastAspect=camera.aspect",SOURCE)
 def test_explicit_frame_remains_available_after_resize(self):
  self.assertIn("frame:()=>!disposed&&frameAvatarCamera(root,camera,THREE,options)",SOURCE)


class CameraFramingDepthClearanceTests(unittest.TestCase):
 def test_depth_extent_adds_clearance_before_padding(self):
  self.assertIn("const depthClearance=Math.max(0,Number.isFinite(size.z)?size.z/2:0)",SOURCE)
  self.assertIn("(Math.max(verticalDistance,horizontalDistance)+depthClearance)*padding",SOURCE)
 def test_depth_clearance_does_not_replace_horizontal_or_vertical_fit(self):
  self.assertIn("Math.max(verticalDistance,horizontalDistance)",SOURCE)
 def test_invalid_depth_does_not_poison_camera_distance(self):
  self.assertIn("Number.isFinite(size.z)?size.z/2:0",SOURCE)


class CameraDirectionValidationTests(unittest.TestCase):
 def test_explicit_direction_must_be_cloneable_and_finite(self):
  self.assertIn('typeof options.direction.clone!=="function"',SOURCE)
  self.assertIn("components.every(Number.isFinite)",SOURCE)
 def test_zero_length_direction_is_rejected(self):
  self.assertIn("lengthSq<1e-12",SOURCE)
 def test_direction_is_normalized_only_after_validation(self):
  self.assertLess(SOURCE.index("lengthSq<1e-12"),SOURCE.index("direction.normalize()"))
 def test_default_direction_remains_forward(self):
  self.assertIn("new THREE.Vector3(0,0,1)",SOURCE)
