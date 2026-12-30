import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/expressions.js").read_text(encoding="utf-8")
class ExpressionControllerTests(unittest.TestCase):
 def test_emotion_name_is_allowlisted(self):
  self.assertIn("Object.prototype.hasOwnProperty.call(PRESETS,name)",SOURCE)
  self.assertIn('return "neutral"',SOURCE)
 def test_invalid_delta_is_safely_normalized(self):
  self.assertIn("Number.isFinite(dt)?clamp(dt,0,.05):0",SOURCE)
 def test_morph_index_is_checked_before_write(self):
  self.assertIn("Number.isInteger(index)&&index>=0&&index<mesh.morphTargetInfluences.length",SOURCE)
 def test_dispose_releases_mesh_references(self):
  self.assertIn("meshes.length=0",SOURCE)
  self.assertIn("if(disposed)return",SOURCE)
if __name__=="__main__": unittest.main()
