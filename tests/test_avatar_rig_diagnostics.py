import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/rig-diagnostics.js").read_text(encoding="utf-8")
class AvatarRigDiagnosticsTests(unittest.TestCase):
 def test_required_and_optional_bone_groups_are_declared(self):
  self.assertIn("root:[/hips/i,/pelvis/i]",SOURCE)
  self.assertIn("head:[/head$/i]",SOURCE)
  self.assertIn("leftHand:",SOURCE);self.assertIn("rightHand:",SOURCE)
 def test_face_morph_capabilities_are_enumerated(self):
  self.assertIn("AK_25_JawOpen",SOURCE)
  self.assertIn("AK_09_EyeBlinkLeft",SOURCE)
  self.assertIn("AK_44_MouthSmileLeft",SOURCE)
 def test_clip_metadata_is_sanitized(self):
  self.assertIn("Array.isArray(clips)?clips:[]",SOURCE)
  self.assertIn("Number.isFinite(clip.duration)",SOURCE)
 def test_report_distinguishes_required_from_optional_missing_bones(self):
  self.assertIn('filter(name=>!boneGroups[name])',SOURCE)
  self.assertIn("missingRequired",SOURCE)
  self.assertIn("missingOptional",SOURCE)
 def test_report_is_immutable_and_scored(self):
  self.assertIn("Object.freeze({",SOURCE)
  self.assertIn("const score=scoreParts.reduce",SOURCE)
 def test_report_formatter_clamps_score(self):
  self.assertIn("Math.max(0,Math.min(100,Number(report.score)||0))",SOURCE)
if __name__=="__main__":unittest.main()


class AvatarRigDuplicateBoneTests(unittest.TestCase):
 def test_duplicate_bone_names_are_counted(self):
  self.assertIn("const bones=[],boneCounts=new Map()",SOURCE)
  self.assertIn("boneCounts.set(node.name,(boneCounts.get(node.name)||0)+1)",SOURCE)
 def test_duplicate_bones_are_sorted_and_immutable(self):
  self.assertIn(".filter(([,count])=>count>1)",SOURCE)
  self.assertIn("Object.freeze({name,count})",SOURCE)
  self.assertIn("duplicateBones:Object.freeze(duplicateBones)",SOURCE)
 def test_duplicate_bones_are_reported_as_warning_not_fatal_error(self):
  self.assertIn("Duplicate bone names found:",SOURCE)
  self.assertIn("ok:missingRequired.length===0",SOURCE)
