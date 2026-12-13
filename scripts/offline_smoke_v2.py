#!/usr/bin/env python3
"""Dedicated MobTube emulator QA; toggles network and restores prior state."""
import argparse
import json
import os
from pathlib import Path
import re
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

def on_saved_page(nodes):
    # The persistent Saved tab is clickable. Look for the screen title instead of UI copy.
    return any(n.get("package") == PKG and n.get("text") == "Saved"
               and n.get("clickable") == "false" for n in nodes)

def stay_saved(seconds=25):
    # Hold the observation window past the app's 22-second Rx request timeout.
    # Use one accessibility snapshot per sample, not two potentially different screens.
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        assert top_mobile(), "MobileActivity exited during cancelled-search watch"
        nodes = dump()
        assert on_saved_page(nodes), "Saved page heading disappeared during cancelled-search watch"
        assert not any(n.get("package") == PKG and (
            n.get("text") in ("Search couldn’t load", "Search results", "Try again")
            or n.get("content-desc") in ("Search couldn’t load", "Search results", "Try again")
        ) for n in nodes), "Prior request overwrote Saved"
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


def validate_more_bounds(node, dpi):
    assert node is not None, "More is not visible"
    assert node.get("package") == PKG
    assert node.get("class") == "android.widget.Button"
    assert all(node.get(state) == "true" for state in ("enabled", "clickable", "focusable"))
    m = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds", ""))
    assert m is not None, "More has no visible bounds"
    x1, y1, x2, y2 = map(int, m.groups())
    minimum = (48 * dpi + 159) // 160
    width, height = x2 - x1, y2 - y1
    assert width >= minimum and height >= minimum, (
        f"More is below 48dp: visible={width}x{height}px, required={minimum}x{minimum}px at {dpi}dpi")
    return width, height

def watch_menu_offline():
    assert all(adb("shell", "settings", "get", "global", setting).strip() == "0"
               for setting in ("wifi_on", "mobile_data")), "Watch menu test requires offline state"
    prefs = "shared_prefs/mobtube_library_v1.xml"
    label = "MobTube local QA card"
    record_id = "aqz-KE-bpKQ"
    more = "More options for " + label
    second_label = "MobTube second QA card"
    shell = ["adb", "-s", args.serial]
    before = None

    def transfer(payload):
        # Positional shell args are fixed; XML bytes are read from stdin, not evaluated.
        subprocess.run([*shell, "shell", "-T",
                        f"run-as {PKG} sh -c 'umask 077; mkdir -p shared_prefs && cat > {prefs}'"],
                       input=payload, check=True, timeout=20)

    def capture():
        return subprocess.check_output([*shell, "exec-out", "run-as", PKG, "cat", prefs], timeout=20)

    def require_more():
        return next((n for n in dump() if n.get("content-desc") == more and n.get("package") == PKG), None)

    def capture_fixture_screen(name):
        # This fixture owns the contents of the screen; never capture a local emulator.
        if os.environ.get("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"emulator-[0-9]+", args.serial):
            return
        try:
            pic = subprocess.check_output([*shell, "exec-out", "screencap", "-p"], timeout=15)
            if not (24 <= len(pic) <= 12_000_000 and pic.startswith(b"\x89PNG\r\n\x1a\n")):
                return
            width, height = struct.unpack(">II", pic[16:24])
            if 0 < width <= 3840 and 0 < height <= 3840:
                (Path(".mobile-qa/evidence") / name).write_bytes(pic)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            print("Fixture screenshot unavailable", flush=True)

    def wide_recent_cards():
        nodes = dump()
        if not any(n.get("package") == PKG and n.get("text") == "Recently opened"
                   and n.get("clickable") == "false" for n in nodes):
            return False
        boxes = []
        for title in (label, second_label):
            card = next((n for n in nodes if n.get("package") == PKG
                         and n.get("content-desc") == title and n.get("clickable") == "true"), None)
            if card is None:
                return False
            m = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", card.get("bounds", ""))
            if m is None:
                return False
            boxes.append(tuple(map(int, m.groups())))
        a, b = boxes
        return a[0] < a[2] <= b[0] < b[2] and a[1] == b[1] and a[1] < min(a[3], b[3])

    def check_wide_recent(dpi):
        rotation = adb("shell", "settings", "get", "system", "user_rotation").strip()
        automatic = adb("shell", "settings", "get", "system", "accelerometer_rotation").strip()
        assert rotation in {"0", "1", "2", "3"} and automatic in {"0", "1"}, (
            "Cannot reliably restore emulator rotation")
        restore = ("free",) if automatic == "1" else ("lock", rotation)
        try:
            adb("shell", "wm", "user-rotation", "lock", "1")
            try:
                wait_for(wide_recent_cards, "rotation retains Recent and shows two cards side by side", seconds=20)
            except AssertionError:
                capture_fixture_screen("recent-offline-landscape-unexpected.png")
                raise
            capture_fixture_screen("recent-offline-landscape.png")
            node = require_more()
            minimum = (48 * dpi + 159) // 160
            bounds = re.findall(r"\d+", node.get("bounds", "")) if node is not None else []
            if len(bounds) != 4 or int(bounds[3]) - int(bounds[1]) < minimum:
                screenshot = subprocess.check_output([*shell, "exec-out", "screencap", "-p"], timeout=20)
                width, height = struct.unpack(">II", screenshot[16:24])
                assert width > height, "Expected a landscape viewport before scrolling"
                x = width * 3 // 5
                adb("shell", "input", "swipe", str(x), str(height * 3 // 4),
                    str(x), str(height // 2), "300")
                wait_for(lambda: require_more() is not None, "landscape More is reachable by scrolling")
            validate_more_bounds(require_more(), dpi)
            tap(more)
            wait_for(lambda: top_mobile() and seen("Save video") and seen("Watch on YouTube"),
                     "landscape More opens the local menu")
            capture_fixture_screen("recent-offline-landscape-menu.png")
            adb("shell", "input", "keyevent", "KEYCODE_BACK")
            wait_for(lambda: top_mobile() and require_more() is not None and not seen("Watch on YouTube"),
                     "landscape Back dismisses More without leaving Recent")
        finally:
            adb("shell", "wm", "user-rotation", *restore)
        wait_for(lambda: require_more() is not None, "Recent card remains after restoring rotation")

    adb("shell", "am", "force-stop", PKG)
    exists = adb("shell", f"run-as {PKG} sh -c 'if test -f {prefs}; then echo present; else echo absent; fi'").strip()
    assert exists in {"present", "absent"}, "Cannot snapshot emulator library"
    backup = adb("shell", f"run-as {PKG} sh -c 'if test -f {prefs}.bak; then echo present; else echo absent; fi'").strip()
    assert backup == "absent", "Existing library rollback file must be left intact"
    if exists == "present":
        before = capture()
    xml = ET.Element("map")
    ET.SubElement(xml, "string", name="recent").text = json.dumps([
        {"id": record_id, "title": label, "meta": ""},
        {"id": "M7lc1UVf-VE", "title": second_label, "meta": ""},
    ])
    ET.SubElement(xml, "string", name="saved").text = "[]"
    try:
        transfer(ET.tostring(xml, encoding="utf-8", xml_declaration=True))
        cold_start()
        tap("Saved")
        wait_for(lambda: seen("Nothing saved yet"), "fixture starts with empty Saved")
        tap("Recent")
        wait_for(lambda: require_more() is not None, "local Recent card exposes visible More")
        dpi_rows = re.findall(r"^(?:Override|Physical) density:\s*(\d+)$",
                              adb("shell", "wm", "density"), re.M)
        assert dpi_rows, "Could not measure Android density"
        capture_fixture_screen("recent-offline-fixture.png")
        validate_more_bounds(require_more(), int(dpi_rows[-1]))
        print("PASS: accessible, enabled More is at least 48dp in both dimensions", flush=True)
        tap(more)
        wait_for(lambda: top_mobile() and seen("Save video") and seen("Watch on YouTube"),
                 "More opens the menu in MobTube; external entry is opt-in")
        capture_fixture_screen("recent-offline-more-menu.png")
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        wait_for(lambda: top_mobile() and require_more() is not None and not seen("Watch on YouTube"),
                 "dismissing the menu stays in MobTube and leaves the local card")
        check_wide_recent(int(dpi_rows[-1]))
        tap(more)
        wait_for(lambda: top_mobile() and seen("Save video"), "dismissal did not save the card")
        tap("Save video")
        wait_for(top_mobile, "Save does not leave MobTube")
        tap("Saved")
        wait_for(lambda: require_more() is not None, "existing Save action puts the card in Saved")

        def persisted():
            value = ET.fromstring(capture()).find("./string[@name='saved']")
            try:
                entries = json.loads(value.text) if value is not None and value.text is not None else []
            except json.JSONDecodeError:
                return False
            return bool(entries) and entries[0]["id"] == record_id

        wait_for(persisted, "Save persisted the same local video ID")
        cold_start()
        tap("Saved")
        wait_for(lambda: require_more() is not None, "saved card still exists after restart")
        tap(more)
        wait_for(lambda: top_mobile() and seen("Remove from Saved") and seen("Watch on YouTube"),
                 "Saved menu keeps Remove and the explicit outbound action")
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        wait_for(top_mobile, "dismissal returns to MobTube on Saved")

        # The same Save action must not replace an unreadable Saved value.
        adb("shell", "am", "force-stop", PKG)
        xml.find("./string[@name='saved']").text = "["
        corrupt = ET.tostring(xml, encoding="utf-8", xml_declaration=True)
        transfer(corrupt)
        cold_start()
        tap("Recent")
        wait_for(lambda: require_more() is not None, "Recent still works with unreadable Saved")
        tap(more)
        wait_for(lambda: top_mobile() and seen("Save video"), "Save remains reachable on the Recent card")
        tap("Save video")
        tap("Saved")
        wait_for(lambda: top_mobile() and seen("Nothing saved yet"),
                 "failed Save leaves the unreadable list unchanged")
        assert capture() == corrupt, "failed Save rewrote unreadable preference bytes"
        print("PASS: unreadable Saved preference preserved byte-for-byte", flush=True)
    finally:
        adb("shell", "am", "force-stop", PKG)
        if before is None:
            adb("shell", f"run-as {PKG} rm -f {prefs} {prefs}.bak")
        else:
            # Remove SharedPreferences' stale rollback file only inside the QA sandbox.
            adb("shell", f"run-as {PKG} rm -f {prefs}.bak")
            transfer(before)
        print("Restored original emulator library state.", flush=True)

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
    wait_for(lambda: on_saved_page(dump()), "Saved is accessible offline")
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    # Home can switch to Trending while offline; require the screen heading,
    # not the persistent clickable Home tab or a vanished older caption.
    wait_for(lambda: any(n.get("package") == PKG and n.get("clickable") == "false"
                         and n.get("text") in ("Home", "Trending") for n in dump()),
             "Back restores Home or its Trending fallback while offline")
    search(f"MobTubeCancelledProbe{int(time.time())}")
    tap("Saved")
    wait_for(lambda: on_saved_page(dump()), "Saved replaces the cancelled search", seconds=10)
    stay_saved()
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    watch_menu_offline()
    if args.online_qa:
        cold_start()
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
