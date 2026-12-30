import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
BUDGET=(ROOT/"static/face/frame-budget.js").read_text(encoding="utf-8")
class AvatarFrameBudgetRuntimeTests(unittest.TestCase):
 def test_runtime_imports_and_configures_frame_budget(self):
  self.assertIn("import {createFrameBudget}",INDEX);self.assertIn("createFrameBudget({targetFrameMs:16.7",INDEX)
 def test_frame_cost_is_measured_around_actual_render(self):
  start=INDEX.index("const renderStarted=performance.now()")
  render=INDEX.index("R.render(S,C)",start)
  observe=INDEX.index("frameBudget.observe(performance.now()-renderStarted",render)
  self.assertLess(start,render);self.assertLess(render,observe)
 def test_adaptive_pixel_ratio_changes_only_when_quality_changes(self):
  self.assertIn("budget.level!==lastQuality",INDEX)
  self.assertIn("R.setPixelRatio(Math.min(window.devicePixelRatio||1,budget.pixelRatio))",INDEX)
 def test_low_quality_can_reduce_render_cadence(self):
  self.assertIn("frameBudget.shouldRender(renderFrame++)",INDEX)
  self.assertIn("every:2",BUDGET)
 def test_frame_budget_is_not_based_on_the_24fps_scheduler_gap(self):
  self.assertIn("performance.now()-renderStarted",INDEX)
  self.assertNotIn("frameBudget.observe(now_-last",INDEX)
 def test_frame_budget_changes_emit_numeric_diagnostics_only(self):
  self.assertIn("avatarEvents.record('state-change','info',{value:budget.level",INDEX)
 def test_frame_budget_is_disposed_with_runtime(self): self.assertIn("frameBudget.dispose()",INDEX)
 def test_frame_cost_is_smoothed_and_hysteresis_protected(self):
  self.assertIn("average+(clamp(cost,0,250)-average)*alpha",BUDGET)
  self.assertIn("average>target*1.18",BUDGET);self.assertIn("average<target*.72",BUDGET)
 def test_quality_presets_keep_pixel_ratio_bounded(self):
  self.assertIn("pixelRatio:0.75",BUDGET);self.assertIn("pixelRatio:1.25",BUDGET)
 def test_disposed_budget_does_not_request_render(self): self.assertIn("if(disposed)return false",BUDGET)
if __name__=="__main__":unittest.main()
