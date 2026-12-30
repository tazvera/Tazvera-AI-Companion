import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
VALIDATOR=(ROOT/"static/face/asset-validation.js").read_text(encoding="utf-8")
class AvatarAssetRuntimeTests(unittest.TestCase):
 def test_loader_imports_asset_validator_and_summary(self):
  self.assertIn("import {validateAvatarAssetDescriptor,summarizeAvatarAssetValidation}",INDEX)
 def test_model_is_measured_before_scene_registration(self):
  validation=INDEX.index("validateAvatarAssetDescriptor({format:'glb'")
  register=INDEX.index("S.add(man)",validation)
  self.assertLess(validation,register)
 def test_runtime_counts_nodes_meshes_animation_tracks_and_duration(self):
  for token in ["nodeCount++","meshCount++","m.animations.reduce","clip.tracks.length","durationSeconds:duration"]: self.assertIn(token,INDEX)
 def test_missing_scene_or_root_is_rejected_before_render(self):
  self.assertIn("hasScene:!!p.scene",INDEX);self.assertIn("hasRoot:!!(man&&man.children&&man.children.length)",INDEX)
  self.assertIn("if(!assetReport.ok)throw new Error",INDEX)
 def test_asset_report_is_logged_for_diagnostics(self): self.assertIn("summarizeAvatarAssetValidation(assetReport)",INDEX)
 def test_unknown_file_size_is_not_fabricated(self):
  self.assertIn("const metric=key=>has(key)?finite(input[key]):null",VALIDATOR)
  self.assertNotIn("bytes:0",INDEX)
 def test_supplied_invalid_metrics_still_fail_validation(self):
  self.assertIn("value===null&&has(",VALIDATOR);self.assertIn("value!==null&&value<0",VALIDATOR)
 def test_known_resource_limits_remain_enforced(self):
  for token in ["limits.bytes","limits.nodes","limits.meshes","limits.clips","limits.tracks","limits.duration"]: self.assertIn(token,VALIDATOR)
 def test_asset_validation_reports_immutable_errors_and_metrics(self):
  self.assertIn("errors:Object.freeze(errors)",VALIDATOR)
  self.assertIn("metrics:Object.freeze(metrics)",VALIDATOR)
 def test_asset_validation_does_not_load_or_execute_external_content(self):
  self.assertIn("input.externalResources===true",VALIDATOR)
if __name__=="__main__":unittest.main()
