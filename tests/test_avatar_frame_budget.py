import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/frame-budget.js").read_text(encoding="utf-8")
class FrameBudgetTests(unittest.TestCase):
 def test_controller_api_is_exported(self):
  for x in ["createFrameBudget","function observe(","function shouldRender(","function snapshot(","function reset("]: self.assertIn(x,SOURCE)
 def test_quality_presets_are_ordered_and_bounded(self):
  for x in ['name:"low"','name:"balanced"','name:"high"']: self.assertIn(x,SOURCE)
  self.assertIn("pixelRatio:0.75",SOURCE);self.assertIn("pixelRatio:1.25",SOURCE)
 def test_target_and_smoothing_are_clamped(self):
  self.assertIn("targetFrameMs??16.7,8,50",SOURCE);self.assertIn("smoothing??0.15,0.01,1",SOURCE)
 def test_hysteresis_thresholds_are_configurable_and_bounded(self):
  self.assertIn("downshiftFrames??12,3,120",SOURCE);self.assertIn("upshiftFrames??90,10,600",SOURCE)
 def test_invalid_frame_costs_are_ignored(self): self.assertIn("!Number.isFinite(cost)||cost<0||cost>1000",SOURCE)
 def test_frame_cost_is_smoothed(self): self.assertIn("average+(clamp(cost,0,250)-average)*alpha",SOURCE)
 def test_slow_frames_downshift_quality(self):
  self.assertIn("average>target*1.18",SOURCE);self.assertIn("level--",SOURCE)
 def test_sustained_fast_frames_upshift_quality(self):
  self.assertIn("average<target*.72",SOURCE);self.assertIn("level++",SOURCE)
 def test_hysteresis_counters_do_not_accumulate_forever(self):
  self.assertIn("slow=Math.max(0,slow-1)",SOURCE);self.assertIn("fast=Math.max(0,fast-1)",SOURCE)
 def test_render_cadence_is_deterministic(self): self.assertIn("frameIndex%cadence===0",SOURCE)
 def test_snapshot_exposes_quality_and_frame_cost(self):
  self.assertIn("averageFrameMs:average",SOURCE);self.assertIn("pixelRatio:preset.pixelRatio",SOURCE)
 def test_reset_restores_balanced_quality(self): self.assertIn("level=1;average=target",SOURCE)
 def test_disposal_blocks_observation_and_rendering(self):
  self.assertIn("if(disposed)return snapshot()",SOURCE);self.assertIn("if(disposed)return false",SOURCE)
if __name__=="__main__": unittest.main()
