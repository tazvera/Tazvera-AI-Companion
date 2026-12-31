import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/avatar-status.js").read_text(encoding="utf-8")
class AvatarStatusTests(unittest.TestCase):
 def test_states_are_allowlisted(self):
  self.assertIn('["loading","ready","error"]',SOURCE)
  self.assertIn("!STATES.includes(next)",SOURCE)
 def test_error_state_uses_assertive_alert(self):
  self.assertIn('state==="error"?"alert":"status"',SOURCE)
  self.assertIn('state==="error"?"assertive":"polite"',SOURCE)
 def test_progress_is_finite_and_bounded(self):
  self.assertIn("!Number.isFinite(number)",SOURCE)
  self.assertIn("Math.max(0,Math.min(1,number))",SOURCE)
 def test_attempt_tokens_reject_stale_callbacks(self):
  self.assertIn("function isCurrent(token)",SOURCE)
  self.assertIn("token===attempt",SOURCE)
 def test_ready_clears_progress_and_keeps_the_attempt_counter(self):
  self.assertIn('if(next==="ready"){state=next;message="";progress=null}',SOURCE)
 def test_dispose_prevents_future_mutations(self):
  self.assertIn("if(disposed||!STATES.includes(next))return false",SOURCE)
  self.assertIn("disposed=true",SOURCE)
if __name__=="__main__":unittest.main()


class AvatarStatusAttemptTokenRegressionTests(unittest.TestCase):
 def test_attempt_counter_is_not_reset_on_ready(self):
  self.assertNotIn("progress=null;attempt=0",SOURCE)
 def test_tokens_are_current_only_during_loading(self):
  self.assertIn('!disposed&&state==="loading"&&token===attempt',SOURCE)
 def test_each_loading_state_advances_attempt_counter(self):
  self.assertIn("progress=null;attempt++",SOURCE)
 def test_ready_state_invalidates_completed_attempt(self):
  self.assertIn('if(next==="ready")',SOURCE)
  self.assertIn('state==="loading"&&token===attempt',SOURCE)
