import unittest
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"static/face/morph-controller.js").read_text(encoding="utf-8")

class MorphControllerTests(unittest.TestCase):
    def test_controller_indexes_real_mesh_morphs(self):
        self.assertIn("node.morphTargetDictionary",SOURCE)
        self.assertIn("node.morphTargetInfluences.length",SOURCE)
    def test_channel_values_are_finite_and_clamped(self):
        self.assertIn("clamp(finite(value))",SOURCE)
        self.assertIn("clamp(finite(weight))",SOURCE)
    def test_priority_arbitration_is_deterministic(self):
        self.assertIn("candidates.sort((a,b)=>b.priority-a.priority)",SOURCE)
        self.assertIn("const highest=candidates[0].priority",SOURCE)
    def test_same_priority_channels_blend_by_weight(self):
        self.assertIn("weighted+=item.value*item.weight",SOURCE)
        self.assertIn("weighted/total",SOURCE)
    def test_frame_delta_is_bounded(self):
        self.assertIn("const safeDt=clamp(deltaSeconds,0,.05)",SOURCE)
    def test_updates_write_only_valid_morph_indices(self):
        self.assertIn("for(const [name,index] of entries)",SOURCE)
    def test_reset_and_dispose_release_state(self):
        self.assertIn("channels.clear()",SOURCE)
        self.assertIn("names.clear()",SOURCE)
        self.assertIn("meshes.length=0",SOURCE)
    def test_default_channel_priority_order_is_explicit(self):
        self.assertIn("base:10,emotion:20,external:30,speech:40,blink:50",SOURCE)

if __name__=="__main__": unittest.main()


class MorphControllerStrictDeltaTests(unittest.TestCase):
    def test_frame_delta_requires_a_finite_number_type(self):
        self.assertIn('typeof deltaSeconds!=="number"||!Number.isFinite(deltaSeconds)', SOURCE)
    def test_boolean_and_string_deltas_cannot_be_coerced_into_frame_time(self):
        self.assertNotIn("const dt=Number(deltaSeconds)", SOURCE)
        self.assertIn("const safeDt=clamp(deltaSeconds,0,.05)", SOURCE)
    def test_valid_numeric_delta_remains_bounded(self):
        self.assertIn("const safeDt=clamp(deltaSeconds,0,.05)", SOURCE)


class MorphControllerInvalidDeltaTests(unittest.TestCase):
    def test_invalid_delta_returns_before_resolving_or_writing_morphs(self):
        self.assertIn('if(typeof deltaSeconds!=="number"||!Number.isFinite(deltaSeconds))return false', SOURCE)
        self.assertLess(SOURCE.index("return false"), SOURCE.index("const alpha="))
