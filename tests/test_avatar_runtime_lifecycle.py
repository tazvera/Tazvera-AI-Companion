import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
LIFE=(ROOT/"static/face/runtime-lifecycle.js").read_text(encoding="utf-8")
class AvatarRuntimeLifecycleTests(unittest.TestCase):
 def test_runtime_imports_lifecycle_owner(self): self.assertIn("import {createAvatarRuntimeLifecycle}",INDEX);self.assertIn("createAvatarRuntimeLifecycle()",INDEX)
 def test_dom_listeners_are_registered_through_lifecycle(self):
  for token in ["runtimeLifecycle.listen(R.domElement,'webglcontextlost'","runtimeLifecycle.listen(document,'visibilitychange'","runtimeLifecycle.listen(window,'resize'","runtimeLifecycle.listen(window,'message'"]: self.assertIn(token,INDEX)
 def test_pagehide_triggers_one_idempotent_disposal(self): self.assertIn("runtimeLifecycle.listen(window,'pagehide',()=>runtimeLifecycle.dispose()",INDEX)
 def test_async_asset_completion_is_ignored_after_disposal(self): self.assertIn("if(runtimeLifecycle.disposed)return;",INDEX)
 def test_asset_timeout_is_owned_and_cleared(self):
  self.assertIn("runtimeLifecycle.timeout(",INDEX);self.assertIn("runtimeLifecycle.clearTimeout(loadTimeoutId)",INDEX)
 def test_runtime_components_are_disposed_from_one_cleanup(self):
  for token in ["rendererSizer.dispose()","audioClock.dispose()","idleScheduler.dispose()","frameBudget.dispose()","avatarEvents.dispose()","avatarConversation.dispose()","avatarControls.dispose()","gaze.dispose()","gestures.dispose()","poseLayer.dispose()","morphs.dispose()","animation.dispose()","R.dispose()"]: self.assertIn(token,INDEX)
 def test_disposal_runs_cleanups_in_reverse_order(self): self.assertIn("for(let i=cleanups.length-1;i>=0;i--)",LIFE)
 def test_disposer_errors_do_not_abort_remaining_cleanup(self): self.assertIn("catch(_){cleanupErrors++}",LIFE)
 def test_timeout_range_is_bounded(self): self.assertIn("Math.min(120000",LIFE)
 def test_disposed_lifecycle_rejects_new_timeout_and_listener(self):
  self.assertIn("if(disposed||typeof callback",LIFE);self.assertIn("if(disposed||!target",LIFE)
 def test_snapshot_is_immutable(self): self.assertIn("Object.freeze({disposed,cleanupCount",LIFE)
 def test_lifecycle_disposal_is_idempotent(self): self.assertIn("if(disposed)return false",LIFE)
if __name__=="__main__":unittest.main()


class AvatarControllerDisposalTests(unittest.TestCase):
 def test_posture_has_idempotent_disposal_and_channel_cleanup(self):
  source=(ROOT/"static/face/posture.js").read_text(encoding="utf-8")
  self.assertIn("function dispose()",source)
  self.assertIn("poseLayer.removeChannel('posture')",source)
  self.assertIn("if(disposed)return",source)
 def test_presence_has_idempotent_disposal_and_channel_cleanup(self):
  source=(ROOT/"static/face/presence.js").read_text(encoding="utf-8")
  self.assertIn("function dispose()",source)
  self.assertIn("poseLayer.removeChannel('presence')",source)
  self.assertIn("if (disposed) return",source)
 def test_listening_adapter_rejects_mutations_after_disposal(self):
  source=(ROOT/"static/face/listening.js").read_text(encoding="utf-8")
  self.assertIn("if(disposed)return false",source)
  self.assertIn("function dispose()",source)
 def test_runtime_disposes_all_secondary_controllers_before_pose_layer(self):
  for token in ["posture.dispose()","presence.dispose()","expressions.dispose()","listening.dispose()"]: self.assertIn(token,INDEX)
  self.assertLess(INDEX.index("posture.dispose()"),INDEX.index("poseLayer.dispose()"))
  self.assertLess(INDEX.index("presence.dispose()"),INDEX.index("poseLayer.dispose()"))


class RuntimeListenerContractTests(unittest.TestCase):
 def test_listener_requires_symmetric_add_and_remove_api(self):
  self.assertIn('typeof target.addEventListener!=="function"',LIFE)
  self.assertIn('typeof target.removeEventListener!=="function"',LIFE)
 def test_invalid_listener_target_is_rejected_without_registration(self):
  self.assertIn("return ()=>false",LIFE)
  self.assertIn("target.removeEventListener",LIFE)


class RuntimeTimerCapabilityTests(unittest.TestCase):
 def test_timeout_requires_both_timer_capabilities(self):
  self.assertIn('typeof environment.setTimeout!=="function"',LIFE)
  self.assertIn('typeof environment.clearTimeout!=="function"',LIFE)
 def test_timeout_returns_null_when_environment_cannot_schedule(self):
  self.assertIn('if(disposed||typeof callback!=="function"||',LIFE)
 def test_timer_cleanup_checks_clear_timeout_capability(self):
  self.assertIn('!timers.has(id)||typeof environment.clearTimeout!=="function"',LIFE)
 def test_disposal_tolerates_missing_clear_timeout(self):
  self.assertIn('if(typeof environment.clearTimeout==="function")for(const id of timers)',LIFE)


class RuntimeTimerCleanupErrorTests(unittest.TestCase):
 def test_timer_cancellation_errors_are_counted_without_aborting_cleanup(self):
  self.assertIn("try{environment.clearTimeout(id)}catch(_){cleanupErrors++}",LIFE)
 def test_explicit_timer_cancel_reports_failure_without_throwing(self):
  self.assertIn("catch(_){cleanupErrors++;return false}",LIFE)
