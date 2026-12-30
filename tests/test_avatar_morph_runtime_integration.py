import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
EXPR=(ROOT/"static/face/expressions.js").read_text(encoding="utf-8")
class MorphRuntimeIntegrationTests(unittest.TestCase):
 def test_runtime_creates_and_disposes_shared_controller(self):
  self.assertIn("morphs=createMorphController(man)",INDEX)
  self.assertIn("if(morphs)morphs.dispose()",INDEX)
 def test_speech_and_blink_use_distinct_priority_channels(self):
  self.assertIn("morphs.set('speech'",INDEX)
  self.assertIn("morphs.set('blink'",INDEX)
 def test_external_brow_state_has_its_own_channel(self):
  self.assertIn("morphs.set('external','AK_03_BrowInnerUp'",INDEX)
 def test_emotion_controller_publishes_values_instead_of_overwriting_runtime(self):
  self.assertIn("morphController.set('emotion',morph,normalized)",EXPR)
  self.assertIn("morphController.clear('emotion')",EXPR)
 def test_frame_resolves_channels_once(self):
  self.assertIn("morphs.update(dt)",INDEX)
  self.assertNotIn("const morph={}",INDEX)
if __name__=="__main__":unittest.main()
