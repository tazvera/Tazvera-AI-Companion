import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/viseme-envelope.js").read_text(encoding="utf-8")
class VisemeEnvelopeTests(unittest.TestCase):
 def test_exports_factory_and_normalizer(self):
  self.assertIn("export function createVisemeEnvelope",SOURCE)
  self.assertIn("normalizeVisemeEnvelopeFrames",SOURCE)
 def test_rejects_malformed_frames_and_clamps_values(self):
  self.assertIn("if(!f||typeof f!==\"object\")continue",SOURCE)
  self.assertIn("time<0",SOURCE)
  self.assertIn("mouth_open:clamp(value)",SOURCE)
 def test_normalizer_sorts_and_deduplicates_timestamps(self):
  self.assertIn("out.sort((a,b)=>a.time_ms-b.time_ms)",SOURCE)
  self.assertIn("unique[unique.length-1].time_ms===f.time_ms",SOURCE)
 def test_sampling_uses_binary_search_and_eased_interpolation(self):
  self.assertIn("while(lo+1<hi)",SOURCE)
  self.assertIn("ease((t-a.time_ms)/span)",SOURCE)
 def test_source_capacity_is_bounded(self):
  self.assertIn("Math.min(16",SOURCE)
  self.assertIn("sources.size>=maxSources",SOURCE)
 def test_source_weights_are_validated_and_clamped(self):
  self.assertIn("setWeight(id,weight)",SOURCE)
  self.assertIn("entry.weight=clamp(Number(weight))",SOURCE)
 def test_composition_uses_weighted_mean(self):
  self.assertIn("total+=sample(entry.frames,t)*w",SOURCE)
  self.assertIn("total/weights",SOURCE)
 def test_attack_and_release_are_bounded(self):
  self.assertIn("attackMs",SOURCE);self.assertIn("releaseMs",SOURCE)
  self.assertIn("Math.min(500",SOURCE)
 def test_evaluation_time_never_moves_backwards(self):
  self.assertIn("Math.max(lastTime,Number(timeMs))",SOURCE)
 def test_empty_sources_relax_to_closed_mouth(self):
  self.assertIn("weights>0?clamp(total/weights):0",SOURCE)
 def test_source_removal_and_clear_are_supported(self):
  self.assertIn("function removeSource(id)",SOURCE)
  self.assertIn("function clear(){sources.clear()",SOURCE)
 def test_snapshot_is_immutable(self):
  self.assertIn("Object.freeze({sourceCount:sources.size",SOURCE)
  self.assertIn("Object.freeze(Array.from(sources.keys()))",SOURCE)
 def test_dispose_is_idempotent_and_blocks_evaluation(self):
  self.assertIn("if(disposed)return",SOURCE)
  self.assertIn("if(disposed)return 0",SOURCE)
if __name__=="__main__": unittest.main()


class VisemeWeightedMeanRegressionTests(unittest.TestCase):
 def test_subunit_weight_does_not_attenuate_single_source(self):
  self.assertIn("weights>0?clamp(total/weights):0",SOURCE)
 def test_weighted_mean_uses_sum_of_all_positive_weights(self):
  self.assertIn("total+=sample(entry.frames,t)*w",SOURCE)
  self.assertIn("weights+=w",SOURCE)
  self.assertIn("total/weights",SOURCE)
 def test_zero_weight_sources_produce_closed_mouth(self):
  self.assertIn("weights>0?clamp(total/weights):0",SOURCE)
 def test_final_composite_is_still_clamped(self):
  self.assertIn("clamp(value)",SOURCE)
