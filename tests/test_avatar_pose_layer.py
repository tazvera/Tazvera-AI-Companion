import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "static/face/pose-layer.js").read_text(encoding="utf-8")


class PoseLayerSourceTests(unittest.TestCase):
    def test_captures_only_bones_with_rotations(self):
        self.assertIn("!node.isBone || !node.rotation", SOURCE)
        self.assertIn("bones.set(key", SOURCE)

    def test_frame_snapshot_clears_previous_offsets(self):
        start = SOURCE.index("function beginFrame()")
        end = SOURCE.index("function add(", start)
        body = SOURCE[start:end]
        self.assertIn("entry.base.x = finite(entry.node.rotation.x)", body)
        self.assertIn("entry.offsets.x = entry.offsets.y = entry.offsets.z = 0", body)

    def test_offsets_are_finite_and_bounded(self):
        self.assertIn("const delta = finite(amount)", SOURCE)
        self.assertIn("clamp(entry.offsets[axis] + delta, -maxOffset, maxOffset)", SOURCE)
        self.assertIn("clamp(finite(amount), -maxOffset, maxOffset)", SOURCE)

    def test_apply_uses_snapshot_plus_offset_not_incremental_rotation(self):
        self.assertIn("entry.node.rotation[axis] = entry.base[axis] + entry.offsets[axis]", SOURCE)
        self.assertNotIn("entry.node.rotation[axis] +=", SOURCE)

    def test_dispose_clears_registry_and_is_idempotent(self):
        self.assertIn("if (disposed) return;", SOURCE)
        self.assertIn("bones.clear()", SOURCE)

    def test_public_api_is_frozen(self):
        self.assertIn("return Object.freeze({", SOURCE)


if __name__ == "__main__":
    unittest.main()
