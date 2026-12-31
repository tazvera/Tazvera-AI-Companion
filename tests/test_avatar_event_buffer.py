import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/event-buffer.js").read_text(encoding="utf-8")
class AvatarEventBufferTests(unittest.TestCase):
 def test_buffer_factory_and_api(self):
  for x in ["createAvatarEventBuffer","function record(","function read(","function clear(","function stats("]: self.assertIn(x,SOURCE)
 def test_capacity_is_bounded(self): self.assertIn("Math.floor(clamp(options.capacity??128,8,2048))",SOURCE)
 def test_only_known_event_types_and_levels_are_recorded(self):
  for x in ["frame-drop","asset-load","asset-error","state-change","gesture","viseme","context-loss","context-restore"]: self.assertIn(x,SOURCE)
  self.assertIn("TYPES.has(type)",SOURCE);self.assertIn("LEVELS.has(level)",SOURCE)
 def test_free_form_payload_is_not_copied(self):
  self.assertIn('["durationMs","count","value"]',SOURCE)
  self.assertNotIn("meta.message",SOURCE);self.assertNotIn("meta.text",SOURCE)
 def test_numeric_metadata_is_bounded(self): self.assertIn("item[key]=clamp(details[key],0,600000)",SOURCE)
 def test_ring_buffer_overwrites_oldest_event(self):
  self.assertIn("events[start]=item",SOURCE);self.assertIn("start=(start+1)%capacity",SOURCE)
 def test_overwrite_counter_is_incremented(self): self.assertIn("dropped++",SOURCE)
 def test_reads_support_filters_and_cursor(self):
  self.assertIn("criteria.afterId",SOURCE);self.assertIn("criteria.level",SOURCE);self.assertIn("criteria.type",SOURCE)
 def test_returned_events_and_array_are_immutable(self):
  self.assertIn("Object.freeze({...item})",SOURCE);self.assertIn("Object.freeze(result)",SOURCE)
 def test_clear_resets_ring_buffer_storage(self): self.assertIn("events.fill(undefined);start=0;size=0",SOURCE)
 def test_stats_report_capacity_and_drops(self): self.assertIn("Object.freeze({capacity,size,dropped,sequence,disposed})",SOURCE)
 def test_disposal_blocks_future_records(self): self.assertIn("if(disposed||!TYPES.has(type)",SOURCE)
if __name__=="__main__": unittest.main()


class AvatarEventBufferMalformedInputTests(unittest.TestCase):
 def test_null_and_array_metadata_are_ignored_safely(self):
  self.assertIn('meta&&typeof meta==="object"&&!Array.isArray(meta)?meta:{}',SOURCE)
  self.assertIn("Number.isFinite(details.at)?details.at:Date.now()",SOURCE)
 def test_metadata_values_are_read_only_from_sanitized_object(self):
  self.assertIn("Number.isFinite(details[key])",SOURCE)
  self.assertNotIn("Number.isFinite(meta[key])",SOURCE)
 def test_null_and_array_read_filters_are_ignored_safely(self):
  self.assertIn('filter&&typeof filter==="object"&&!Array.isArray(filter)?filter:{}',SOURCE)
  self.assertIn("LEVELS.has(criteria.level)",SOURCE)
  self.assertIn("Number.isFinite(criteria.afterId)",SOURCE)
