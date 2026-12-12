#!/usr/bin/env python3
"""Confirm the QA log literals are compiled into the exact APK we test."""
import argparse
import re
import zipfile

MARKERS = (
    b"MobTubePlaybackQa", b"STAGE ACTIVITY_ENTRY", b"STAGE PLAYER_BOUND",
    b"STAGE FORMAT_REQUEST", b"FIRST_FRAME",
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
