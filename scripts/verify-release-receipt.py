"""Require independently measured, same-attempt live controls before APK upload."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys

APK = Path(".mobile-qa/install/MobTube-arm64-debug.apk")
INSTALL = Path(".mobile-qa/evidence/installed-apk-sha256.txt")
LIVE = Path(".mobile-qa/live-controls.json")
STEPS = ("first_frame", "position_advance", "pause", "seek", "back")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def verify(apk, install, live, env):
    commit, run, attempt = (env.get(k, "") for k in
                            ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"))
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or any(
        not re.fullmatch(r"[1-9][0-9]*", x) for x in (run, attempt)
    ):
        raise ValueError("missing GitHub candidate/run identity")
    with apk.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if install.read_text(encoding="ascii") != digest + "\n":
        raise ValueError("no matching emulator APK byte attestation")
    if not live.is_file() or live.stat().st_size > 2048:
        raise ValueError("missing or oversized live controls receipt")
    data = json.loads(live.read_text(encoding="ascii"), object_pairs_hook=unique_object)
    expected = {"schema": "mobtube-live-emulator-v1", "commit": commit, "run_id": run,
                "run_attempt": attempt, "apk_sha256": digest, "source": "live-in-app"}
    if type(data) is not dict or data.keys() != expected.keys() | set(STEPS):
        raise ValueError("unexpected live controls receipt fields")
    if any(data[k] != v for k, v in expected.items()) or any(data[k] is not True for k in STEPS):
        raise ValueError("live controls not all proven on this exact run and APK")


if __name__ == "__main__":
    try:
        verify(APK, INSTALL, LIVE, os.environ)
    except (OSError, ValueError) as exc:
        print("APK upload withheld: " + (str(exc) if isinstance(exc, ValueError)
                                       and not isinstance(exc, (json.JSONDecodeError, UnicodeError))
                                       else "invalid or unreadable verification evidence"), file=sys.stderr)
        sys.exit(1)
    print("Exact installed APK and same-run live controls verified.")
