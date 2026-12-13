#!/usr/bin/env python3
"""Confirm the QA log literals are compiled into the exact APK we test."""
import argparse
import re
import zipfile

MARKERS = (
    b"MobTubePlaybackQa", b"STAGE ACTIVITY_ENTRY", b"STAGE PLAYER_BOUND",
    b"STAGE FORMAT_REQUEST", b"FIRST_FRAME",
    b"BACK_UP_DELIVERED", b"BACK_UP_HANDLED", b"BACK_UP_UNHANDLED",
    b"BACK_OVERLAY_CONSUMED", b"BACK_FINISH_REQUESTED", b"BACK_FINISH_REALLY",
    b"STAGE FORMAT_COMPLETED", b"STAGE FORMAT_DISPOSED", b"STAGE FORMAT_VALUE",
    b"STAGE FORMAT_NO_TARGET", b"STAGE FORMAT_HANDOFF",
)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk")
    args = parser.parse_args()
    with zipfile.ZipFile(args.apk) as apk:
        dex_files = [name for name in apk.namelist() if re.fullmatch(r"classes\d*\.dex", name)]
        missing = set(MARKERS)
        for name in dex_files:
            data = apk.read(name)
            missing = {marker for marker in missing if marker + b"\0" not in data}
    if missing:
        raise SystemExit("QA marker literals missing: " + ", ".join(x.decode("ascii") for x in sorted(missing)))
    print("QA marker literals present in APK DEX (runtime execution checked separately).")

if __name__ == "__main__":
    main()
