import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
CLOCK=(ROOT/"static/face/audio-clock.js").read_text(encoding="utf-8")
class AvatarAudioClockRuntimeTests(unittest.TestCase):
 def test_audio_clock_module_is_imported_and_created_once(self):
  self.assertIn("import {createAudioClock} from '/static/face/audio-clock.js'",INDEX)
  self.assertIn("const audioClock=createAudioClock(",INDEX)
 def test_viseme_start_seeks_clock_to_authoritative_snapshot(self):
  self.assertIn("audioClock.seek(clock,performance.now())",INDEX)
  self.assertIn("frames=normalizeVisemeFrames(state.visemes||[])",INDEX)
 def test_audio_clock_messages_are_sampled_with_monotonic_wall_time(self):
  self.assertIn("audioClock.sample(clock,performance.now())",INDEX)
 def test_render_loop_reads_interpolated_clock(self):
  self.assertIn("clock=audioClock.read(performance.now())",INDEX)
  self.assertIn("sampleViseme(frames,clock)",INDEX)
 def test_pause_control_freezes_and_resumes_audio_clock(self):
  self.assertIn("audioClock.setPaused(value)",INDEX)
 def test_stop_event_resets_audio_clock_and_viseme_timeline(self):
  self.assertIn("audioClock.seek(0,performance.now())",INDEX)
  self.assertIn("frames=null;clock=0",INDEX)
 def test_clock_is_disposed_with_avatar_runtime(self):
  self.assertIn("audioClock.dispose()",INDEX)
 def test_clock_rejects_stale_and_out_of_order_samples(self):
  self.assertIn("w<lastSample",CLOCK)
  self.assertIn("elapsed>staleAfter",CLOCK)
 def test_clock_read_is_bounded_when_uninitialized_or_disposed(self):
  self.assertIn("if(!initialized||disposed)return 0",CLOCK)
 def test_clock_pause_returns_last_media_position(self):
  self.assertIn("||paused)return clamp(media+offset,0,MAX_CLOCK_MS)",CLOCK)
if __name__=="__main__":unittest.main()
