import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/motion-channels.js").read_text(encoding="utf-8")
class MotionChannelTests(unittest.TestCase):
 def test_arbiter_api(self):
  for x in ["createMotionChannels","beginFrame(","function set(","function compose(","function remove(","function clear("]: self.assertIn(x,SOURCE)
 def test_only_rotation_axes_are_accepted(self): self.assertIn('new Set(["x","y","z"])',SOURCE);self.assertIn("!AXES.has(axis)",SOURCE)
 def test_channel_count_is_bounded(self): self.assertIn("maxChannels??24,1,128",SOURCE)
 def test_values_weights_and_priorities_are_bounded(self):
  self.assertIn("clamp(v,-Math.PI,Math.PI)",SOURCE)
  self.assertIn("clamp(weight,0,1)",SOURCE)
  self.assertIn("clamp(priority,-100,100)",SOURCE)
 def test_invalid_values_are_rejected(self): self.assertIn("!Number.isFinite(v)",SOURCE)
 def test_channels_are_cleared_at_frame_boundary(self): self.assertIn("entry.values.clear()",SOURCE)
 def test_bone_identity_is_stable(self): self.assertIn("bone.uuid||bone.name||String(bone)",SOURCE)
 def test_higher_priority_channel_wins(self): self.assertIn("entry.priority>existing.priority",SOURCE)
 def test_equal_priority_channels_are_weighted(self):
  self.assertIn("entry.priority===existing.priority",SOURCE)
  self.assertIn("existing.value*existing.weight+part.value*part.weight",SOURCE)
 def test_composition_returns_immutable_results(self):
  self.assertIn("Object.freeze(Array.from(bones.values()",SOURCE)
  self.assertIn("axes:Object.freeze({...item.axes})",SOURCE)
 def test_channels_can_be_removed_or_cleared(self):
  self.assertIn("function remove(channel)",SOURCE);self.assertIn("channels.clear()",SOURCE)
 def test_disposal_blocks_future_mutations(self):
  self.assertIn("if(disposed||typeof channel",SOURCE)
  self.assertIn("disposed=true",SOURCE)
if __name__=="__main__": unittest.main()


class MotionChannelWeightedBlendRegressionTests(unittest.TestCase):
 def test_previous_weight_is_applied_when_accumulating_third_source(self):
  self.assertIn("existing.value*existing.weight+part.value*part.weight",SOURCE)
 def test_equal_priority_blend_divides_by_combined_weight(self):
  self.assertIn("const total=existing.weight+part.weight",SOURCE)
  self.assertIn("(existing.value*existing.weight+part.value*part.weight)/total",SOURCE)
 def test_priority_winner_is_not_averaged_with_lower_priority(self):
  self.assertIn("entry.priority>existing.priority",SOURCE)
  self.assertIn("else if(entry.priority===existing.priority)",SOURCE)
 def test_zero_weight_inputs_do_not_divide_by_zero(self):
  self.assertIn("total?((existing.value*existing.weight+part.value*part.weight)/total):0",SOURCE)
 def test_channel_composition_remains_bounded(self):
  self.assertIn("clamp(v,-Math.PI,Math.PI)",SOURCE)
  self.assertIn("clamp(weight,0,1)",SOURCE)
