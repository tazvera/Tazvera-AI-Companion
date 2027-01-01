import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/animation-controller.js").read_text(encoding="utf-8")
class AnimationControllerTests(unittest.TestCase):
 def test_clip_registry_rejects_invalid_and_duplicate_names(self):
  self.assertIn("typeof clip.name!==\"string\"",SOURCE)
  self.assertIn("actions.has(clip.name)",SOURCE)
 def test_crossfade_stops_previous_action_gradually(self):
  self.assertIn("current.fadeOut(duration)",SOURCE)
  self.assertIn("next.fadeIn(duration).play()",SOURCE)
 def test_loop_and_once_modes_are_explicit(self):
  self.assertIn("once?THREE.LoopOnce:THREE.LoopRepeat",SOURCE)
  self.assertIn("next.clampWhenFinished=once",SOURCE)
 def test_action_controls_are_available(self):
  self.assertIn("function pause()",SOURCE);self.assertIn("function resume()",SOURCE)
 def test_delta_time_is_bounded(self):
  self.assertIn("Math.min(.05,value)",SOURCE)
 def test_dispose_stops_and_releases_actions(self):
  self.assertIn("for(const action of actions.values())action.stop()",SOURCE)
  self.assertIn("actions.clear()",SOURCE);self.assertIn("durations.clear()",SOURCE)
if __name__=="__main__":unittest.main()


class AnimationFinishedStateTests(unittest.TestCase):
 def test_finished_event_clears_only_the_current_action(self):
  self.assertIn("event.action!==current",SOURCE)
  self.assertIn('current=null;currentName=""',SOURCE)
 def test_finished_listener_is_registered_and_removed(self):
  self.assertIn('mixer.addEventListener("finished",onFinished)',SOURCE)
  self.assertIn('mixer.removeEventListener("finished",onFinished)',SOURCE)
 def test_finished_event_is_ignored_after_disposal(self):
  self.assertIn("if(disposed||!event||event.action!==current)return",SOURCE)


class AnimationFinishedCallbackTests(unittest.TestCase):
 def test_finished_callback_runs_only_after_current_action_finishes(self):
  self.assertIn("event.action!==current",SOURCE)
  self.assertIn("options.onFinished(finishedName,event)",SOURCE)
 def test_finished_callback_errors_do_not_break_mixer_dispatch(self):
  self.assertIn("try{options.onFinished(finishedName,event)}catch(_)",SOURCE)
 def test_runtime_uses_controller_owned_finished_callback(self):
  runtime=(Path(__file__).resolve().parents[1]/"static/face/index.html").read_text(encoding="utf-8")
  self.assertIn("onFinished(name){if(name!==\"idle_breathe\")play(\"idle_breathe\")}",runtime)
  self.assertNotIn("mixer.addEventListener('finished',()=>play('idle_breathe'))",runtime)
