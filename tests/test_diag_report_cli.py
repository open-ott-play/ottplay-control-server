"""Redacted player diagnostics: status snapshot, typed timeline and no mutations."""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "cli" / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ott = load("diag_ott", "ott.py")
wb = load("diag_workbench", "workbench.py")
RUNTIME = "native-one"


class Client:
    def __init__(self):
        self.timeout = 20
        self.calls = []

    def call_receipt(self, target, action, params):
        self.calls.append((target, action, copy.deepcopy(params)))
        if action == "capabilities":
            data = {"version": 1, "player": {"version": "0.5.15", "platform": "webos-native", "runtime": RUNTIME},
                    "lifecycle": [], "input": [], "playback": ["previous_channel", "next_channel", "pause", "resume"],
                    "inspect": {"version": 1, "sections": ["doctor", "snapshot", "operation"]},
                    "playback_failure_versions": [2, 3]}
        elif action == "status":
            data = {"uuid": "device-one", "ready": True, "channels": 12,
                    "preplay": {"phase": "playing", "last_failure": None, "phase_elapsed_ms": 900},
                    "command_activity": {"version": 1, "scope": "remote_ingress", "entries": [
                        {"sequence": 2, "action": "status", "age_ms": 100, "result": "ok"},
                        {"sequence": 1, "action": "input", "age_ms": 400, "result": "ok"}]},
                    "playback_failure": None, "private": "never exported"}
        else:
            raise AssertionError("Unexpected mutation or operation: " + action)
        return {"request_id": format(len(self.calls), "032x"), "status": "ok", "data": data}


class DiagTest(unittest.TestCase):
    def setUp(self):
        self.client = Client()

    def execute(self, words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = wb.run(ott, self.client, "web", words, 20)
        return code, out.getvalue()

    def test_status_timeline_is_redacted_and_read_only(self):
        code, text = self.execute(["diag", "--json"])
        self.assertEqual(code, 0)
        result = json.loads(text)
        self.assertEqual(result["evaluator"], "diag-v1")
        self.assertEqual(result["status"]["uuid"], "device-one")
        self.assertNotIn("private", result["status"])
        self.assertNotIn("never exported", text)
        timeline = result["timeline"]
        self.assertEqual([row["kind"] for row in timeline], ["playback", "input", "input"])
        self.assertEqual(timeline[1]["code"], "input")
        self.assertEqual(timeline[2]["code"], "status")
        self.assertEqual([call[1] for call in self.client.calls], ["capabilities", "status"])
        self.assertEqual(self.client.calls[1][2], {"playback_failure_version": 3})

    def test_saved_diagnostics_summary_is_readable_offline(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "case"
            code, _ = self.execute(["diag", "--out", str(path), "--json"])
            self.assertEqual(code, 0)
            self.assertTrue((path / "manifest.json").is_file())
            client = self.client
            self.client = Client()
            out = io.StringIO()
            with contextlib.redirect_stdout(out), mock.patch.object(
                    wb, "Workbench", side_effect=AssertionError("offline summary must not contact a player")):
                code = wb.run(ott, self.client, "web", ["diag", "--summary", str(path)], 20)
            self.assertEqual(code, 0)
            self.assertIn("Diagnostics captured:", out.getvalue())
            self.assertIn("Timeline events: 3.", out.getvalue())
            self.client = client


if __name__ == "__main__":
    unittest.main()
