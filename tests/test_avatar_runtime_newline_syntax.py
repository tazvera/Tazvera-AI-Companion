import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/index.html").read_text(encoding="utf-8")
class AvatarRuntimeSyntaxRegressionTests(unittest.TestCase):
 def test_runtime_has_no_literal_backslash_n_tokens(self):
  self.assertNotIn("\\nfunction onContextLost",SOURCE)
  self.assertNotIn("\\nfunction onVisibilityChange",SOURCE)
 def test_handlers_are_separate_source_lines(self):
  self.assertIn("\nfunction onContextLost",SOURCE)
  self.assertIn("\nfunction onVisibilityChange",SOURCE)
if __name__=="__main__": unittest.main()
