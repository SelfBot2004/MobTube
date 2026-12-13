"""Host regression tests: no device, network or APK credentials required."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("release_receipt", Path(__file__).with_name("verify-release-receipt.py"))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class ReleaseReceiptTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.apk, self.install, self.live = (Path(root.name, name) for name in ("apk", "installed", "live"))
        self.apk.write_bytes(b"candidate-file-bytes")
        digest = hashlib.sha256(self.apk.read_bytes()).hexdigest()
        self.install.write_text(digest + "\n")
        self.env = {"GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "92", "GITHUB_RUN_ATTEMPT": "2"}
        self.data = {"schema": "mobtube-live-emulator-v1", "commit": self.env["GITHUB_SHA"],
                     "run_id": "92", "run_attempt": "2", "apk_sha256": digest,
                     "source": "live-in-app", **dict.fromkeys(gate.STEPS, True)}

    def check(self):
        gate.verify(self.apk, self.install, self.live, self.env)

    def write(self):
        self.live.write_text(json.dumps(self.data))

    def test_exact_record_passes(self):
        self.write()
        self.check()

    def test_absent_or_oversized_receipt_fails(self):
        with self.assertRaises(ValueError):
            self.check()
        self.live.write_text(" " * 2049)
        with self.assertRaises(ValueError):
            self.check()

    def test_changed_deliverable_fails(self):
        self.write()
        self.apk.write_bytes(b"uninstalled-alternate")
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_candidate_or_attempt_fails(self):
        for key, value in (("commit", "b" * 40), ("run_id", "93"), ("run_attempt", "1"),
                           ("apk_sha256", "0" * 64), ("source", "offline")):
            with self.subTest(field=key):
                before = self.data[key]
                self.data[key] = value
                self.write()
                with self.assertRaises(ValueError):
                    self.check()
                self.data[key] = before

    def test_control_missing_failed_or_not_boolean_fails(self):
        for control in gate.STEPS:
            for value in (None, False, 1, "true"):
                with self.subTest(control=control, value=value):
                    self.data[control] = value
                    if value is None:
                        del self.data[control]
                    self.write()
                    with self.assertRaises(ValueError):
                        self.check()
                    self.data[control] = True

    def test_duplicate_keys_fail(self):
        self.live.write_text('{"first_frame":false,' + json.dumps(self.data)[1:])
        with self.assertRaises(ValueError):
            self.check()


if __name__ == "__main__":
    unittest.main()
