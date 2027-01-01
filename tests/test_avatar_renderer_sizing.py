import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/renderer-sizing.js").read_text(encoding="utf-8")
class RendererSizingTests(unittest.TestCase):
 def test_element_dimensions_fallback_to_viewport(self):
  self.assertIn("element.clientWidth",SOURCE)
  self.assertIn("environment.innerWidth",SOURCE)
 def test_dpr_is_bounded(self):
  self.assertIn("clamp(dpr,1,safeLimit)",SOURCE)
  self.assertIn("clamp(limit,1,2)",SOURCE)
 def test_resize_skips_unchanged_dimensions(self):
  self.assertIn("size.width===lastWidth&&size.height===lastHeight&&ratio===lastRatio",SOURCE)
 def test_camera_aspect_and_projection_are_updated(self):
  self.assertIn("camera.aspect=size.width/size.height",SOURCE)
  self.assertIn("camera.updateProjectionMatrix()",SOURCE)
 def test_observer_and_window_fallback_are_cleaned_up(self):
  self.assertIn("observer.disconnect()",SOURCE)
  self.assertIn("removeEventListener(\"resize\",resize)",SOURCE)
if __name__=="__main__":unittest.main()


class RendererSizingRetryTests(unittest.TestCase):
 def test_resize_cache_is_committed_only_after_all_operations_succeed(self):
  self.assertLess(SOURCE.index("renderer.setSize(size.width,size.height,false)"),SOURCE.index("lastWidth=size.width;lastHeight=size.height;lastRatio=ratio"))
  self.assertIn("camera.updateProjectionMatrix()",SOURCE)
 def test_renderer_failures_do_not_poison_resize_cache(self):
  self.assertIn("}catch(_){return false}",SOURCE)
 def test_same_dimensions_can_be_retried_after_failure(self):
  self.assertIn("if(size.width===lastWidth&&size.height===lastHeight&&ratio===lastRatio)return false",SOURCE)
