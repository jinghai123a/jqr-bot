"""Unit tests for bot probe HTTP service."""
from __future__ import annotations

import http.client
import json
import sys
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bot_probe import events  # noqa: E402
from bot_probe.server import ProbeHttpHandler, reset_server_state_for_tests, start_probe_server  # noqa: E402


class ProbeEventsTests(unittest.TestCase):
    def setUp(self) -> None:
        events.reset_events_for_tests()

    def test_drain_empty(self) -> None:
        self.assertEqual(events.drain_events(), [])
        self.assertFalse(events.events_pending())

    def test_enqueue_and_drain(self) -> None:
        events.enqueue_event({"a": 1})
        self.assertTrue(events.events_pending())
        out = events.drain_events()
        self.assertEqual(out, [{"a": 1}])
        self.assertFalse(events.events_pending())


class ProbeServerTests(unittest.TestCase):
    def setUp(self) -> None:
        events.reset_events_for_tests()
        reset_server_state_for_tests()

    def test_start_disabled_does_not_mark_started(self) -> None:
        started: list[bool] = []

        def on_started() -> None:
            started.append(True)

        start_probe_server(port=0, enabled=False, on_started=on_started)
        time.sleep(0.05)
        self.assertEqual(started, [])

    def test_integration_paths_and_invalid_json(self) -> None:
        from http.server import HTTPServer

        class _OneShotHandler(ProbeHttpHandler):
            pass

        for path, body, expect_status, expect_queue in (
            ("/event", json.dumps({"command": "1"}), 200, 1),
            ("/api/probe/event", json.dumps({"command": "余额"}), 200, 1),
            ("/unknown", "{}", 404, 0),
            ("/event", "not-json", 400, 0),
        ):
            events.reset_events_for_tests()
            srv_holder: dict[str, HTTPServer] = {}
            ready = threading.Event()

            def _serve_once(holder=srv_holder, evt=ready) -> None:
                srv = HTTPServer(("127.0.0.1", 0), _OneShotHandler)
                holder["srv"] = srv
                evt.set()
                srv.handle_request()

            th = threading.Thread(target=_serve_once, daemon=True)
            th.start()
            self.assertTrue(ready.wait(timeout=2), msg=f"server not ready for path={path}")
            port = srv_holder["srv"].server_address[1]
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
            try:
                conn.request("POST", path, body=body, headers={"Content-Type": "application/json"})
                resp = conn.getresponse()
                self.assertEqual(resp.status, expect_status, msg=f"path={path}")
                resp.read()
            finally:
                conn.close()
                th.join(timeout=2)
                if "srv" in srv_holder:
                    srv_holder["srv"].server_close()
            drained = events.drain_events()
            self.assertEqual(len(drained), expect_queue, msg=f"path={path}")

    def test_integration_post_to_free_port(self) -> None:
        from http.server import HTTPServer

        events.reset_events_for_tests()
        reset_server_state_for_tests()
        srv_holder: dict[str, HTTPServer] = {}
        ready = threading.Event()

        def _serve() -> None:
            srv = HTTPServer(("127.0.0.1", 0), ProbeHttpHandler)
            srv_holder["srv"] = srv
            ready.set()
            srv.handle_request()

        th = threading.Thread(target=_serve, daemon=True)
        th.start()
        self.assertTrue(ready.wait(timeout=2))
        port = srv_holder["srv"].server_address[1]

        payload = json.dumps({"sender": "test", "command": "ping"})
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            conn.request("POST", "/event", body=payload, headers={"Content-Type": "application/json"})
            resp = conn.getresponse()
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.read(), b"ok")
        finally:
            conn.close()
            th.join(timeout=2)
            if "srv" in srv_holder:
                srv_holder["srv"].server_close()

        drained = events.drain_events()
        self.assertEqual(len(drained), 1)
        self.assertEqual(drained[0]["command"], "ping")


if __name__ == "__main__":
    unittest.main()
