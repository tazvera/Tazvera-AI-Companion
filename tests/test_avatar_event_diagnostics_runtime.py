import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"static/face/index.html").read_text(encoding="utf-8")
BUFFER=(ROOT/"static/face/event-buffer.js").read_text(encoding="utf-8")
class AvatarEventDiagnosticsRuntimeTests(unittest.TestCase):
 def test_runtime_imports_bounded_event_buffer(self): self.assertIn("import {createAvatarEventBuffer}",INDEX);self.assertIn("createAvatarEventBuffer({capacity:256})",INDEX)
 def test_webgl_context_loss_and_restore_are_recorded(self):
  self.assertIn("record('context-loss','warn'",INDEX);self.assertIn("record('context-restore','info'",INDEX)
 def test_asset_load_and_error_are_recorded_without_error_text(self):
  self.assertIn("record('asset-load','info'",INDEX);self.assertIn("record('asset-error','error'",INDEX)
  self.assertNotIn("record('asset-error','error',{message:",INDEX)
 def test_frame_skips_are_counted(self): self.assertIn("record('frame-drop','debug'",INDEX)
 def test_conversation_events_record_revision_only(self):
  self.assertIn("record('state-change','debug',{count:1,value:state.revision",INDEX)
 def test_diagnostic_buffer_is_disposed_on_pagehide(self): self.assertIn("avatarEvents.dispose()",INDEX)
 def test_buffer_has_fixed_capacity_and_drop_count(self):
  self.assertIn("new Array(capacity)",BUFFER);self.assertIn("dropped++",BUFFER)
 def test_buffer_rejects_unknown_event_names(self): self.assertIn("TYPES.has(type)",BUFFER)
 def test_buffer_never_copies_free_form_message_payloads(self):
  self.assertIn('["durationMs","count","value"]',BUFFER)
  self.assertNotIn("meta.message",BUFFER);self.assertNotIn("meta.text",BUFFER)
 def test_buffer_reads_return_frozen_event_copies(self):
  self.assertIn("Object.freeze({...item})",BUFFER);self.assertIn("Object.freeze(result)",BUFFER)
if __name__=="__main__":unittest.main()
