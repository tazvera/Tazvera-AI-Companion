import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/index.html").read_text(encoding="utf-8")
class AvatarLoadTimeoutTests(unittest.TestCase):
 def test_timeout_handle_is_retained(self):
  self.assertIn("let loadTimeoutId",SOURCE)
  self.assertIn("loadTimeoutId=setTimeout",SOURCE)
 def test_timeout_is_cleared_after_settlement(self):
  self.assertIn(".finally(()=>clearTimeout(loadTimeoutId))",SOURCE)
 def test_failure_path_still_reports_load_error(self):
  self.assertIn("Avatar assets timed out",SOURCE)
  self.assertIn("चेहरा लोड नहीं हुआ",SOURCE)
if __name__=="__main__": unittest.main()
