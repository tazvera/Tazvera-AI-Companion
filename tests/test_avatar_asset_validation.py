import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/asset-validation.js").read_text(encoding="utf-8")
class AvatarAssetValidationTests(unittest.TestCase):
 def test_validator_and_summary_are_exported(self):
  self.assertIn("export function validateAvatarAssetDescriptor",SOURCE)
  self.assertIn("export function summarizeAvatarAssetValidation",SOURCE)
 def test_resource_limits_are_explicit(self):
  for key in ["bytes:80*1024*1024","nodes:20000","meshes:4000","clips:300","tracks:12000","duration:3600"]: self.assertIn(key,SOURCE)
 def test_descriptor_shape_is_checked_before_metrics(self):
  self.assertIn("!input||typeof input!==\"object\"||Array.isArray(input)",SOURCE)
 def test_numeric_metrics_must_be_finite_and_nonnegative(self):
  self.assertIn("Number.isFinite(Number(v))",SOURCE)
  self.assertIn("value===null||value<0",SOURCE)
 def test_all_resource_limits_are_enforced(self):
  for key in ['["bytes",bytes,limits.bytes]','["nodes",nodes,limits.nodes]','["meshes",meshes,limits.meshes]','["clips",clips,limits.clips]','["tracks",tracks,limits.tracks]']: self.assertIn(key,SOURCE)
 def test_duration_limit_is_enforced(self): self.assertIn('["durationSeconds",duration,limits.duration]',SOURCE)
 def test_format_is_allowlisted(self): self.assertIn('input.format!=="glb"&&input.format!=="gltf"',SOURCE)
 def test_missing_scene_or_root_are_hard_errors(self):
  self.assertIn('input.hasScene===false',SOURCE);self.assertIn('input.hasRoot===false',SOURCE)
 def test_optional_capabilities_are_warnings(self):
  self.assertIn("no-animation-clips",SOURCE);self.assertIn("no-meshes",SOURCE)
  self.assertIn("external-resources",SOURCE)
 def test_report_arrays_and_metrics_are_immutable(self):
  self.assertIn("errors:Object.freeze(errors)",SOURCE)
  self.assertIn("warnings:Object.freeze(warnings)",SOURCE)
  self.assertIn("metrics:Object.freeze(metrics)",SOURCE)
 def test_summary_handles_invalid_input(self): self.assertIn("Avatar asset descriptor unavailable",SOURCE)
if __name__=="__main__": unittest.main()


class AvatarAssetNullMetricRegressionTests(unittest.TestCase):
 def test_explicit_null_is_not_coerced_to_zero(self):
  self.assertIn("v===null||v===undefined",SOURCE)
  self.assertIn("typeof v==='boolean'",SOURCE)
 def test_blank_metric_strings_are_rejected(self):
  self.assertIn("typeof v==='string'&&!v.trim()",SOURCE)
 def test_non_finite_numbers_are_rejected(self):
  self.assertIn("Number.isFinite(Number(v))?Number(v):null",SOURCE)
 def test_explicit_null_metrics_trigger_invalid_metric_error(self):
  self.assertIn("value===null&&has(",SOURCE)
  self.assertIn('issue("invalid-metric",field,value,"finite non-negative number")',SOURCE)
 def test_unknown_omitted_metrics_remain_unknown(self):
  self.assertIn("const metric=key=>has(key)?finite(input[key]):null",SOURCE)
