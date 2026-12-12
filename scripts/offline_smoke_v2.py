#!/usr/bin/env python3
"""Dedicated MobTube emulator QA; toggles network and restores prior state."""
import argparse
import struct
from collections import Counter
import subprocess
import time
import xml.etree.ElementTree as ET

from live_search_smoke import PKG, COMP, activity_is_resumed, bounds_center
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("serial", help="dedicated Android emulator serial, e.g. emulator-5554")
parser.add_argument("--online-qa", action="store_true", help="also verify Search recovery after restoring working Internet")
args = parser.parse_args()

def adb(*cmd):
    return subprocess.check_output(["adb", "-s", args.serial, *cmd], text=True, timeout=20)

def wait_for(check, description, seconds=50):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if check():
                print("PASS:", description, flush=True)
                return
        except (ET.ParseError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
        time.sleep(1)
    raise AssertionError(description)

def dump():
    adb("shell", "uiautomator", "dump", "/data/local/tmp/mobtube-offline.xml")
    return list(ET.fromstring(adb("shell", "cat", "/data/local/tmp/mobtube-offline.xml")).iter("node"))

def seen(*texts):
    return any((n.get("text") in texts or n.get("content-desc") in texts) and
               n.get("package") == PKG for n in dump())

def tap(label):
    n = next(n for n in dump() if n.get("text") == label or n.get("content-desc") == label)
    screenshot = subprocess.check_output(["adb", "-s", args.serial, "exec-out", "screencap", "-p"], timeout=20)
    assert screenshot.startswith(b"\x89PNG\r\n\x1a\n"), "Missing screen dimensions"
    x, y = bounds_center(n.get("bounds"), *struct.unpack(">II", screenshot[16:24]))
    adb("shell", "input", "tap", str(x), str(y))

def search(query):
    tap("Search videos")
    adb("shell", "input", "keyevent", "KEYCODE_MOVE_END")
    # Batch deletion into one adb call; preceding test probes are short and single-line.
    adb("shell", "input", "keyevent", *(["KEYCODE_DEL"] * 100))
    adb("shell", "input", "text", query.replace(" ", "%s"))
    tap("Submit search")

def stay_saved(seconds=25):
    # Hold the observation window past the app's 22-second Rx request timeout.
    # A late response must not replace the saved library or show Search's Retry.
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        assert top_mobile(), "MobileActivity exited during cancelled-search watch"
        assert seen("Long-press a video to save or remove it."), "Saved disappeared during cancelled-search watch"
        assert not seen("Search couldn’t load", "Search results", "Try again"), "Prior request overwrote Saved"
        time.sleep(1)
    print("PASS: cancelled search did not overwrite Saved", flush=True)

def restore_network():
    adb("shell", "svc", "wifi", "enable" if prior["wifi_on"] == "1" else "disable")
    adb("shell", "svc", "data", "enable" if prior["mobile_data"] == "1" else "disable")

def top_mobile():
    return activity_is_resumed(adb("shell", "dumpsys", "activity", "activities"), COMP)

def cold_start():
    adb("shell", "am", "force-stop", PKG)
    assert "Status: ok" in adb("shell", "am", "start", "-W", "-n", COMP)
    wait_for(top_mobile, "MobileActivity is foreground")
    wait_for(lambda: seen("Search videos"), "phone search UI visible")

if not args.serial.startswith("emulator-") or adb("shell", "getprop", "ro.kernel.qemu").strip() != "1":
    raise SystemExit("Refusing to change network state on non-emulator device.")

prior = {k: adb("shell", "settings", "get", "global", k).strip() for k in ("wifi_on", "mobile_data")}
if not all(v in {"0", "1"} for v in prior.values()):
    raise SystemExit(f"Cannot reliably restore network state: {prior}")

try:
    # Epoch output avoids local timezone, rollover and adb shell quote ambiguity.
    before = Counter(adb("logcat", "-d", "-b", "crash", "-v", "epoch").splitlines())
    adb("shell", "svc", "wifi", "disable")
    adb("shell", "svc", "data", "disable")
    cold_start()
    search(f"MobTubeOfflineProbe{int(time.time())}")
    wait_for(lambda: seen("Search couldn’t load"), "offline search fails with bounded, meaningful error")
    wait_for(lambda: seen("Try again"), "offline search offers Retry")
    tap("Saved")
    wait_for(lambda: seen("Nothing saved yet") or seen("Long-press a video to save or remove it."), "Saved is accessible offline")
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    # Home can switch to Trending while offline; require the screen heading,
    # not the persistent clickable Home tab or a vanished older caption.
    wait_for(lambda: any(n.get("package") == PKG and n.get("clickable") == "false"
                         and n.get("text") in ("Home", "Trending") for n in dump()),
             "Back restores Home or its Trending fallback while offline")
    search(f"MobTubeCancelledProbe{int(time.time())}")
    tap("Saved")
    stay_saved()
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    if args.online_qa:
        search("Big Buck Bunny")
        wait_for(lambda: seen("Search couldn’t load"), "known public title fails cleanly while offline")
        restore_network()
        # Validated network may take a few seconds after enabling Wi-Fi/data.
        wait_for(lambda: any("VALIDATED" in line and ("WIFI" in line or "CELLULAR" in line or "ETHERNET" in line)
                             for line in adb("shell", "dumpsys", "connectivity").splitlines()),
                 "emulator network validated after restoration")
        tap("Try again")
        wait_for(lambda: any(n.get("class") == "android.widget.LinearLayout" and
                             n.get("clickable") == "true" and n.get("package") == PKG and
                             "big buck bunny" in (n.get("content-desc") or "").casefold()
                             for n in dump()),
                 "same original query returns a tappable video after network recovery", seconds=60)
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
    cold_start()
    adb("shell", "am", "start", "-W", "-n", COMP, "-a", "android.intent.action.SEND", "-t", "text/plain",
        "--es", "android.intent.extra.TEXT", "https://example.invalid/watch?v=aqz-KE-bpKQ")
    wait_for(top_mobile, "unrelated shared URL does not launch player")
    after = Counter(adb("logcat", "-d", "-b", "crash", "-v", "epoch").splitlines())
    fresh = "\n".join((after - before).elements())
    assert f"Process: {PKG}," not in fresh, fresh
    print("PASS: no MobTube fatal crash during test\nNOTE: offline smoke is not live search / playback proof.")
finally:
    restore_network()
    adb("shell", "rm", "-f", "/data/local/tmp/mobtube-offline.xml")
