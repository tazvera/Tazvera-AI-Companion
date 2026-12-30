import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
VALIDATOR=(ROOT/"static/face/viseme-validation.js").read_text(encoding="utf-8")
SAMPLER=(ROOT/"static/face/visemes.js").read_text(encoding="utf-8")
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
class VisemeContractTests(unittest.TestCase):
 def test_normalizer_emits_sampler_contract(self):
  self.assertIn("mouth_open: clamp(rawValue)",VALIDATOR)
 def test_sampler_accepts_normalized_and_legacy_values(self):
  self.assertIn("frame.mouth_open??frame.value??frame.weight",SAMPLER)
 def test_sampler_has_no_per_frame_sort_filter_or_map(self):
  self.assertNotIn(".filter(",SAMPLER);self.assertNotIn(".sort(",SAMPLER);self.assertNotIn(".map(",SAMPLER)
 def test_interpolation_uses_binary_search(self):
  self.assertIn("while(low+1<high)",SAMPLER)
 def test_timeline_completion_helpers_exist(self):
  self.assertIn("export function getVisemeDuration",SAMPLER)
  self.assertIn("export function isVisemeTimelineComplete",SAMPLER)
 def test_runtime_normalizes_before_sampling(self):
  self.assertIn("frames=normalizeVisemeFrames(state.visemes||[])",INDEX)
  self.assertIn("sampleViseme(frames,clock)",INDEX)
if __name__=="__main__":unittest.main()
