import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
STATE=(ROOT/"static/face/conversation-state.js").read_text(encoding="utf-8")
class AvatarConversationRuntimeTests(unittest.TestCase):
 def test_event_dispatch_snapshot_is_used_by_runtime(self):
  self.assertIn("const state=avatarConversation.dispatch(d)",INDEX)
  self.assertIn("talking=state.speaking",INDEX)
  self.assertIn("expressions.setEmotion(state.emotion)",INDEX)
 def test_viseme_frames_use_validated_snapshot_and_clock(self):
  self.assertIn("normalizeVisemeFrames(state.visemes||[])",INDEX)
  self.assertIn("clock=state.audioTimeMs",INDEX)
 def test_empty_viseme_list_does_not_start_speech(self):
  self.assertIn("state.speaking=!!(state.visemes&&state.visemes.length)",STATE)
 def test_manual_talk_resets_previous_viseme_timeline(self):
  self.assertIn("state.visemes=null;state.audioTimeMs=0",STATE)
 def test_external_mouth_and_brow_use_normalized_state(self):
  self.assertIn("mouthGoal=state.mouthOpen",INDEX)
  self.assertIn("morphs.set('external','AK_03_BrowInnerUp',state.browRaise)",INDEX)
if __name__=="__main__":unittest.main()
