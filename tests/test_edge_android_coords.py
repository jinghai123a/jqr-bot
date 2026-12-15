"""edge_android 坐标与 pinned-coords 同步测试。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class EdgeAndroidCoordSyncTests(unittest.TestCase):
    def test_sync_matches_pinned(self) -> None:
        left_path = ROOT / "edge_android" / "settle-left" / "edge_config.json"
        right_path = ROOT / "edge_android" / "listener-right" / "edge_config.json"
        prev_left = left_path.read_bytes() if left_path.is_file() else None
        prev_right = right_path.read_bytes() if right_path.is_file() else None
        env = os.environ.copy()
        env.setdefault("EDGE_BRAIN_JWT_SECRET", "unit-test-edge-android-coords-secret-32b")
        try:
            subprocess.check_call(
                [sys.executable, str(ROOT / "scripts" / "sync_edge_android_coords.py")],
                cwd=ROOT,
                env=env,
            )
            pinned = json.loads((ROOT / "config" / "pinned-coords.json").read_text(encoding="utf-8"))
            left = json.loads(left_path.read_text(encoding="utf-8"))
            right = json.loads(right_path.read_text(encoding="utf-8"))
            pc, pl = pinned["clicker"], pinned["listener"]
            self.assertEqual(left["coords"]["gallery_check_top3"], pc["gallery_check_top3"])
            self.assertEqual(left["coords"]["gallery_batch_send"], pc["gallery_batch_send"])
            self.assertEqual(left["coords"]["attach_image_bottom"], pc["attach_image_bottom"])
            self.assertEqual(right["coords"]["send"], pl["send"])
        finally:
            for path, prev in ((left_path, prev_left), (right_path, prev_right)):
                if prev is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_bytes(prev)


if __name__ == "__main__":
    unittest.main()
