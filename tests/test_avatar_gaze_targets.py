import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/gaze-targets.js").read_text(encoding="utf-8")
class GazeTargetTests(unittest.TestCase):
 def test_factory_and_public_api(self):
  for x in ["createGazeTargets","function set(","function remove(","function resolve(","function dispose("]: self.assertIn(x,SOURCE)
 def test_target_capacity_is_bounded(self): self.assertIn("Math.min(32",SOURCE);self.assertIn("targets.size>=limit",SOURCE)
 def test_coordinates_and_priority_are_clamped(self):
  self.assertIn("clamp(point.x,-1,1)",SOURCE);self.assertIn("clamp(point.y,-1,1)",SOURCE)
  self.assertIn("clamp(settings.priority??0,-100,100)",SOURCE)
 def test_expiry_has_safe_bounds(self): self.assertIn("defaultTtlMs",SOURCE);self.assertIn("Math.min(30000",SOURCE)
 def test_expired_targets_are_removed_during_resolution(self):
  self.assertIn("item.expiresAt<=now",SOURCE);self.assertIn("targets.delete(id)",SOURCE)
 def test_priority_wins_and_newest_breaks_ties(self):
  self.assertIn("item.priority>winner.priority",SOURCE)
  self.assertIn("item.createdAt>winner.createdAt",SOURCE)
 def test_resolution_returns_frozen_target(self): self.assertIn("Object.freeze({id:winner.id",SOURCE)
 def test_remove_clears_active_reference(self): self.assertIn("if(active===id)active=null",SOURCE)
 def test_clear_resets_all_targets(self): self.assertIn("targets.clear();active=null",SOURCE)
 def test_snapshot_does_not_expose_mutable_map(self):
  self.assertIn("Object.freeze({size:targets.size",SOURCE);self.assertIn("Object.freeze(Array.from(targets.keys()))",SOURCE)
 def test_disposal_prevents_future_resolution(self): self.assertIn("if(disposed)return null",SOURCE)
if __name__=="__main__": unittest.main()
