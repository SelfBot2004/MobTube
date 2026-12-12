#!/usr/bin/env python3
"""Structural fixture only: fake signature XML is never a signing or trust test."""
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile
root = Path("tv/dads")
assets = "config.xml index.html icon.png styles.css app.js modtube-video.js".split()
sig = b'<Signature xmlns="http://www.w3.org/2000/09/xmldsig#"/>'
def run(wgt):
    return subprocess.run(["sh", "scripts/verify-dads-tv.sh", str(root), str(wgt)], capture_output=True, text=True)
with tempfile.TemporaryDirectory() as temp:
    wgt = Path(temp) / "fixture.wgt"
    for case in ("allowlist", "extra", "tampered", "missing_signature"):
        with ZipFile(wgt, "w") as archive:
            for name in assets:
                payload = (root / name).read_bytes()
                archive.writestr(name, payload if case != "tampered" or name != "app.js" else payload + b"\n// changed")
            archive.writestr("author-signature.xml", sig)
            if case != "missing_signature":
                archive.writestr("signature1.xml", sig)
            if case == "extra":
                archive.writestr("developer-notes.txt", b"not allowed")
        result = run(wgt)
        assert (result.returncode == 0) == (case == "allowlist"), (case, result.stdout, result.stderr)
        if case == "allowlist":
            assert "trust, device eligibility and runtime NOT verified" in result.stdout
print("PASS: matching runtime inventory; rejects extra, changed and missing-signature packages.")
