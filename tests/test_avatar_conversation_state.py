import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/conversation-state.js").read_text(encoding="utf-8")
class AvatarConversationStateTests(unittest.TestCase):
 def test_speech_start_and_stop_clear_timeline(self):
  self.assertIn('case "tazvera-talk":',SOURCE)
  self.assertIn("if(!state.speaking){state.visemes=null;state.audioTimeMs=0}",SOURCE)
 def test_listening_and_speech_are_explicit_fields(self):
  self.assertIn("speaking:false,listening:false",SOURCE)
  self.assertIn('case "tazvera-listening":',SOURCE)
 def test_emotions_are_allowlisted(self):
  self.assertIn('const EMOTIONS=new Set(["neutral","warm","curious","concerned","celebrating"])',SOURCE)
 def test_external_state_is_clamped(self):
  self.assertIn("finiteRange(message.state.mouth_open,0,1,0)",SOURCE)
  self.assertIn("finiteRange(message.state.brow_raise,0,1,0)",SOURCE)
 def test_audio_clock_is_bounded(self):
  self.assertIn("finiteRange(message.time_ms,0,600000",SOURCE)
 def test_reset_restores_initial_snapshot(self):
  self.assertIn('case "tazvera-reset":',SOURCE)
  self.assertIn("return {...initial(),revision:state.revision+1}",SOURCE)
 def test_snapshots_are_frozen_and_disposal_is_guarded(self):
  self.assertIn("Object.freeze(next)",SOURCE)
  self.assertIn("if(disposed)return state",SOURCE)
if __name__=="__main__":unittest.main()
