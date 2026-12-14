"""Remote-only route on the disposable API 30 Android TV emulator."""
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

PKG = "com.selfbot2004.modtube.home"

def adb(*args):
    return subprocess.check_output(["adb", *args], text=True, timeout=18)

def key(code):
    adb("shell", "input", "keyevent", code)

def screen(title, focus):
    for _ in range(10):
        try:
            adb("shell", "uiautomator", "dump", "/data/local/tmp/modtube-home-smoke.xml")
            xml = ET.fromstring(adb("shell", "cat", "/data/local/tmp/modtube-home-smoke.xml"))
            nodes = [n for n in xml.iter("node") if n.get("package") == PKG]
            if any(n.get("text") == title for n in nodes) and any(
                n.get("text") == focus and n.get("class") == "android.widget.Button" and n.get("focused") == "true"
                for n in nodes
            ):
                print(f"PASS: {title}; focus {focus}", flush=True)
                return
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ET.ParseError):
            pass
        time.sleep(.4)
    raise AssertionError(f"Expected {title} with remote focus on {focus}")

def launch():
    result = adb("shell", "am", "start", "-W", "-S", "-a", "android.intent.action.MAIN",
                 "-c", "android.intent.category.LEANBACK_LAUNCHER", "-n", PKG + "/.HomeActivity")
    if "Status: ok" not in result:
        raise RuntimeError("Android TV launcher failed to start the app")

if __name__ == "__main__":
    devices = [line.strip() for line in adb("devices").splitlines()[1:] if line.strip()]
    if (os.environ.get("GITHUB_ACTIONS") != "true" or len(devices) != 1
            or not re.fullmatch(r"emulator-[0-9]+\s+device", devices[0])
            or adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "30"
            or adb("shell", "pm", "has-feature", "android.software.leanback").strip() != "true"):
        raise SystemExit("Refusing to install outside a dedicated Android TV 11 CI emulator")

    apks = sorted(Path(sys.argv[1]).glob('*-debug.apk'))
    if len(apks) != 1:
        raise SystemExit('Expected exactly one offline debug APK')
    adb("install", str(apks[0]))
    if "android.permission.INTERNET" in adb("shell", "dumpsys", "package", PKG):
        raise AssertionError("Offline preview unexpectedly requests Internet permission")
    launch()
    screen("Home", "Open demo item")
    key("KEYCODE_DPAD_DOWN")
    screen("Home", "Saved")
    key("KEYCODE_DPAD_CENTER")
    screen("Saved library", "Open demo to save")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "Save demo")
    key("KEYCODE_BACK")
    screen("Saved library", "Open demo to save")
    key("KEYCODE_DPAD_DOWN")
    screen("Saved library", "Return to Home")
    key("KEYCODE_DPAD_CENTER")
    screen("Home", "Saved")
    key("KEYCODE_DPAD_UP")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "Save demo")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "View Saved library")
    key("KEYCODE_DPAD_CENTER")
    screen("Saved library", "Open saved demo item")
    key("KEYCODE_BACK")
    screen("Offline demo item", "View Saved library")
    key("KEYCODE_DPAD_CENTER")
    screen("Saved library", "Open saved demo item")
    key("KEYCODE_DPAD_DOWN")
    screen("Saved library", "Back to demo")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "View Saved library")
    key("KEYCODE_BACK")
    screen("Home", "Open demo item")
    launch()
    screen("Home", "Open demo item")
    key("KEYCODE_DPAD_DOWN")
    key("KEYCODE_DPAD_CENTER")
    screen("Saved library", "Open saved demo item")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "Remove demo from Saved")
    key("KEYCODE_DPAD_CENTER")
    screen("Remove saved demo?", "Keep saved")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "Remove demo from Saved")
    key("KEYCODE_DPAD_CENTER")
    screen("Remove saved demo?", "Keep saved")
    key("KEYCODE_BACK")
    screen("Offline demo item", "Remove demo from Saved")
    key("KEYCODE_BACK")
    screen("Saved library", "Open saved demo item")

    # Cancel/Back did not touch storage, even after restarting the process.
    launch()
    screen("Home", "Open demo item")
    key("KEYCODE_DPAD_DOWN")
    key("KEYCODE_DPAD_CENTER")
    screen("Saved library", "Open saved demo item")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "Remove demo from Saved")
    key("KEYCODE_DPAD_CENTER")
    screen("Remove saved demo?", "Keep saved")
    key("KEYCODE_DPAD_DOWN")
    screen("Remove saved demo?", "Remove demo")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "Save demo")
    key("KEYCODE_BACK")
    screen("Saved library", "Open demo to save")
    key("KEYCODE_BACK")
    screen("Home", "Saved")
    launch()
    screen("Home", "Open demo item")
    key("KEYCODE_DPAD_DOWN")
    key("KEYCODE_DPAD_CENTER")
    screen("Saved library", "Open demo to save")
    key("KEYCODE_DPAD_CENTER")
    screen("Offline demo item", "Save demo")
    key("KEYCODE_DPAD_CENTER")
    screen("Saved library", "Open saved demo item")
    key("KEYCODE_BACK")
    screen("Home", "Saved")
    launch()
    screen("Home", "Open demo item")
    key("KEYCODE_DPAD_DOWN")
    key("KEYCODE_DPAD_CENTER")
    screen("Saved library", "Open saved demo item")
    print("PASS: ModTube Home offline remote route. No real device or live player tested.")
