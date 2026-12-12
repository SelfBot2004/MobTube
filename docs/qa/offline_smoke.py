#!/usr/bin/env python3
"""Dedicated MobTube emulator QA; toggles network and restores prior state."""
import argparse
import re
import subprocess
import time
import xml.etree.ElementTree as ET

PKG = "com.selfbot2004.mobtube"
COMP = PKG + "/com.liskovsoft.smartyoutubetv2.tv.mobile.MobileActivity"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("serial", help="dedicated Android emulator serial, e.g. emulator-5554")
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
    l, t, r, b = map(int, re.findall(r"\d+", n.get("bounds")))
    adb("shell", "input", "tap", str((l+r)//2), str((t+b)//2))

def top_mobile():
    return any(PKG in l and "MobileActivity" in l for l in adb("shell", "dumpsys", "activity", "activities").splitlines()
               if re.search(r"topResumedActivity|mResumedActivity", l))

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
    started = adb("shell", "date", "+%m-%d_%H:%M:%S.000").strip().replace("_", " ")
    adb("shell", "svc", "wifi", "disable")
    adb("shell", "svc", "data", "disable")
    cold_start()
    tap("Search videos")
    adb("shell", "input", "text", f"MobTubeOfflineProbe{int(time.time())}")
    tap("Submit search")
    wait_for(lambda: seen("Search couldn’t load"), "offline search fails with bounded, meaningful error")
    wait_for(lambda: seen("Try again"), "offline search offers Retry")
    tap("Saved")
    wait_for(lambda: seen("Nothing saved yet") or seen("Long-press a video to save or remove it."), "Saved is accessible offline")
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    wait_for(lambda: seen("For you"), "Back restores Home while offline")
    cold_start()
    adb("shell", "am", "start", "-W", "-n", COMP, "-a", "android.intent.action.SEND", "-t", "text/plain",
        "--es", "android.intent.extra.TEXT", "https://example.invalid/watch?v=aqz-KE-bpKQ")
    wait_for(top_mobile, "unrelated shared URL does not launch player")
    crash = adb("logcat", "-d", "-b", "crash", "-T", started)
    assert f"Process: {PKG}" not in crash, crash
    print("PASS: no MobTube fatal crash during test\nNOTE: offline smoke is not live search / playback proof.")
finally:
    adb("shell", "svc", "wifi", "enable" if prior["wifi_on"] == "1" else "disable")
    adb("shell", "svc", "data", "enable" if prior["mobile_data"] == "1" else "disable")
    adb("shell", "rm", "-f", "/data/local/tmp/mobtube-offline.xml")
