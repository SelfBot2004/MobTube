#!/usr/bin/env python3
"""Assert a live Search result via the actual phone UI. Does not prove playback."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import struct
import time
import xml.etree.ElementTree as ET

PKG = "com.selfbot2004.mobtube"
COMP = PKG + "/com.liskovsoft.smartyoutubetv2.tv.mobile.MobileActivity"
REMOTE = "/data/local/tmp/mobtube-live-search.xml"
TITLE = "Big Buck Bunny"
PLAYER = PKG + "/com.liskovsoft.smartyoutubetv2.tv.ui.playback.PlaybackActivity"
BOUNDS = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")

def bounds_center(bounds, width, height):
    hit = BOUNDS.fullmatch(bounds or "")
    assert hit, f"Invalid bounds {bounds!r}"
    left, top, right, bottom = map(int, hit.groups())
    assert 0 <= left < right <= width and 0 <= top < bottom <= height, f"Offscreen bounds {bounds!r} at {width}×{height}"
    return (left + right) // 2, (top + bottom) // 2

def activity_is_resumed(output, component):
    package, cls = component.split("/", 1)
    short = cls.removeprefix(package)
    variants = {cls, short}
    return any(re.search(r"\b(?:topResumedActivity|mResumedActivity)\b", line) and
               any(re.search(r"(?:^|\s)" + re.escape(package + "/" + c) + r"(?=\s|[}]|$)", line)
                   for c in variants) for line in output.splitlines())

def window_focus_class(output, app_uid=None, windows=""):
    """Return a fixed class; never persist a WindowManager title."""
    # Android 14 DisplayContent puts mCurrentFocus under each Display block.
    display_ids = list(re.finditer(r"^[ \t]*Display: mDisplayId=(\d+)\b[^\n]*$", output, re.MULTILINE))
    default_displays = [
        output[header.end():display_ids[i + 1].start() if i + 1 < len(display_ids) else len(output)]
        for i, header in enumerate(display_ids) if header.group(1) == "0"
    ]
    if len(default_displays) != 1:
        return "UNAVAILABLE"
    focus = re.findall(r"^[ \t]*mCurrentFocus=(.+)$", default_displays[0], re.MULTILINE)
    if len(focus) != 1:
        return "UNAVAILABLE"
    record = focus[0].strip()
    if record == "null":
        return "NONE"
    match = re.fullmatch(r"Window\{[\da-fA-F]+ u\d+ (.+)\}", record)
    if not match:
        return "UNAVAILABLE"
    label = match.group(1)
    if label == PLAYER:
        return "PLAYBACK_ACTIVITY"
    if label == COMP:
        return "MOBILE_ACTIVITY"
    if label == "Splash Screen " + PKG or label.startswith("SnapshotStartingWindow for taskId="):
        return "STARTING_WINDOW"
    if label in ("InputMethod", "InputMethodDialog") or label.startswith("com.google.android.inputmethod.latin/"):
        return "IME"
    if label.startswith("com.android.systemui/"):
        return "SYSTEM_UI"
    if label == PKG or label.startswith(PKG + "/"):
        return "OTHER_MOBTUBE_WINDOW"
    # Query display focus and per-window owner separately; the default dump can omit Display headers.
    # Join the exact Window record; never persist its identifier, title, or UID.
    headers = list(re.finditer(r"^[ \t]*Window #\d+ (Window\{[^\n]+\}):[ \t]*$", windows, re.MULTILINE))
    owners = []
    if app_uid is not None:
        for i, header in enumerate(headers):
            if header.group(1) != record:
                continue
            end = headers[i + 1].start() if i + 1 < len(headers) else len(windows)
            owners.append(re.findall(r"^[ \t]*mOwnerUid=(\d+)\b", windows[header.end():end], re.MULTILINE))
    if len(owners) == 1 and len(owners[0]) == 1:
        return "OTHER_MOBTUBE_UID" if int(owners[0][0]) == app_uid else "OTHER_NON_MOBTUBE_UID"
    return "OTHER_WINDOW"

def app_uid_from_package_list(output):
    pattern = r"^package:" + re.escape(PKG) + r"[ \t]+uid:(\d+)[ \t]*$"
    values = re.findall(pattern, output, re.MULTILINE)
    return int(values[0]) if len(values) == 1 else None

def ci_failure_screenshot_allowed(serial, github_actions, kernel_qemu):
    return (github_actions == "true" and kernel_qemu == "1"
            and re.fullmatch(r"emulator-[0-9]+", serial) is not None)

def matching_card(nodes, title=TITLE):
    return next((n for n in nodes if n.get("package") == PKG
                 and n.get("clickable") == n.get("enabled") == "true"
                 and not (n.get("content-desc") or "").startswith("More options for ")
                 and title.casefold() in (n.get("content-desc") or "").casefold()
                 and n.get("class") != "android.widget.EditText"), None)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("serial")
    p.add_argument("--evidence", type=Path, required=True)
    a = p.parse_args()
    a.evidence.mkdir(parents=True, exist_ok=True)

    def adb(*args, binary=False):
        return subprocess.check_output(["adb", "-s", a.serial, *args], text=not binary, timeout=14)

    # Retain only allowlisted deltas and do not mask the one-press gate.
    back_labels = ("BACK_UP_DELIVERED", "BACK_UP_HANDLED", "BACK_UP_UNHANDLED",
                   "BACK_OVERLAY_CONSUMED", "BACK_FINISH_REQUESTED", "BACK_FINISH_REALLY")

    def back_counters(pid=None):
        try:
            current = adb("shell", "pidof", "-s", PKG).strip()
            if not current.isdecimal() or (pid and current != pid):
                return None, None
            lines = adb("logcat", "-d", "--pid=" + current, "-b", "main", "-v", "raw",
                        "-s", "MobTubePlaybackQa:V", "*:S").splitlines()
            return current, {label: sum(line.strip() == label for line in lines) for label in back_labels}
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return None, None

    app_uid = None

    def current_window_focus():
        cmd = ["adb", "-s", a.serial, "shell", "dumpsys", "window"]
        try:
            displays = subprocess.check_output([*cmd, "displays"], text=True, timeout=3, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return "UNAVAILABLE"
        label = window_focus_class(displays)
        if label != "OTHER_WINDOW" or app_uid is None:
            return label
        try:
            windows = subprocess.check_output([*cmd, "windows"], text=True, timeout=2, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return label
        return window_focus_class(displays, app_uid, windows)

    def save_ci_player_screenshot(filename):
        # Public test fixture on the disposable hosted emulator only, never a handset.
        if os.environ.get("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"emulator-[0-9]+", a.serial):
            return
        try:
            if not ci_failure_screenshot_allowed(a.serial, os.environ.get("GITHUB_ACTIONS"),
                                                  adb("shell", "getprop", "ro.kernel.qemu").strip()):
                return
            shot = adb("exec-out", "screencap", "-p", binary=True)
            if not (24 <= len(shot) <= 12_000_000 and shot.startswith(b"\x89PNG\r\n\x1a\n")):
                return
            width, height = struct.unpack(">II", shot[16:24])
            if 0 < width <= 3840 and 0 < height <= 3840:
                (a.evidence / filename).write_bytes(shot)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            print("PLAYER_SCREENSHOT_UNAVAILABLE", flush=True)

    def snapshot():
        adb("shell", "uiautomator", "dump", REMOTE)
        xml = adb("shell", "cat", REMOTE)
        (a.evidence / "search-live.xml").write_text(xml)
        return list(ET.fromstring(xml).iter("node"))

    def poll(fn, seconds=50):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            try:
                value = fn(snapshot())
                if value is not None:
                    return value
            except (ET.ParseError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                pass
            time.sleep(1)
        return None

    def node_by_desc(nodes, target):
        return next((n for n in nodes if n.get("package") == PKG and n.get("content-desc") == target), None)

    def wait_resumed(component, filename):
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            out = adb("shell", "dumpsys", "activity", "activities")
            (a.evidence / filename).write_text(out)
            if activity_is_resumed(out, component): return
            time.sleep(1)
        raise AssertionError(f"Expected foreground activity {component}")

    def tap(node):
        assert node is not None, "Expected MobTube UI action missing"
        screenshot = adb("exec-out", "screencap", "-p", binary=True)
        assert screenshot.startswith(b"\x89PNG\r\n\x1a\n"), "Missing screen dimensions"
        width, height = struct.unpack(">II", screenshot[16:24])
        assert width < height, "Expected portrait from baseline smoke"
        x, y = bounds_center(node.get("bounds"), width, height)
        adb("shell", "input", "tap", str(x), str(y))

    try:
        assert any(line.strip() == f"package:{PKG}" for line in adb("shell", "pm", "list", "packages", PKG).splitlines()), f"Expected exact APK package: {PKG}"
        try:
            app_uid = app_uid_from_package_list(adb("shell", "cmd", "package", "list", "packages", "-U", "--user", "0", PKG))
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass  # UID is optional diagnostics, not a release gate.
        adb("shell", "am", "force-stop", PKG)
        assert "Status: ok" in adb("shell", "am", "start", "-W", "-n", COMP)
        tap(poll(lambda n: node_by_desc(n, "Search videos")))
        adb("shell", "input", "text", TITLE.replace(" ", "%s"))
        submit = poll(lambda n: node_by_desc(n, "Submit search"), seconds=10)
        if submit is not None:
            tap(submit)
        else:
            # A fullscreen IME can hide the real Search button. Use the actual
            # hardware/IME Enter path handled by MobileActivity, not a deep link.
            adb("shell", "input", "keyevent", "KEYCODE_ENTER")
            print("Submit button hidden; sent Enter to the active search input.", flush=True)
        def outcome(nodes):
            # Require the submitted-search screen, not a similarly named Home card.
            if not any(n.get("package") == PKG and n.get("text") == "Search results" for n in nodes):
                return None
            card = matching_card(nodes)
            if card is not None:
                return ("PASS", card)
            if message := next((n.get("text") for n in nodes if n.get("package") == PKG and n.get("text") in
                                ("Search couldn’t load", "No matching videos", "No videos returned")), None):
                return ("FAIL", message)
            return None
        result = poll(outcome)
        (a.evidence / "search-live.png").write_bytes(adb("exec-out", "screencap", "-p", binary=True))
        assert result and result[0] == "PASS", f"No live tappable result: {result!r}"
        card = result[1]
        print(f"LIVE_SEARCH_PASS: {card.get('content-desc')!r}", flush=True)
        adb("logcat", "-c")
        tap(card)
        wait_resumed(PLAYER, "search-route.txt")
        print("SEARCH_RESULT_ROUTE_PASS: tapped result opened the MobTube player activity.", flush=True)
        def restored_card():
            return poll(lambda nodes: matching_card(nodes) if any(
                n.get("text") == "Search results" and n.get("package") == PKG
                for n in nodes) else None, seconds=18)

        # Observe this first real video open after force-stop, before an early-Back
        # probe can leave an asynchronous lookup running in the same process.
        (a.evidence / "search-probe-order.txt").write_text(
            "fresh-open/frame/delayed-back/early-back\n")
        playback_pid = adb("shell", "pidof", "-s", PKG).strip()
        assert playback_pid.isdecimal(), "Missing MobTube PID for fresh video open"

        deadline = time.monotonic() + 40
        seen = set()
        stages = ("ACTIVITY_ENTRY", "PLAYER_BOUND", "FORMAT_REQUEST",
                  "FORMAT_ERROR", "FORMAT_UNPLAYABLE", "FORMAT_EMPTY",
                  "FORMAT_COMPLETED", "FORMAT_DISPOSED", "FORMAT_VALUE",
                  "FORMAT_NO_TARGET", "FORMAT_HANDOFF", "FORMAT_WORKER_ENTER",
                  "FORMAT_WORKER_EXIT", "FORMAT_MAIN_HEARTBEAT", "FORMAT_MONITOR_ACQUIRED",
                  "FORMAT_LOOKUP_PREPARED", "FORMAT_LOOKUP_RETURNED")
        while time.monotonic() < deadline:
            pid = adb("shell", "pidof", "-s", PKG).strip()
            assert pid == playback_pid, "MobTube process changed during video frame probe"
            lines = adb("logcat", "-d", "--pid=" + playback_pid, "-b", "main", "-v", "raw", "-s", "MobTubePlaybackQa:V", "*:S")
            seen.update(line.strip() for line in lines.splitlines())
            if "FIRST_FRAME" in seen:
                break
            time.sleep(1)
        frame = "FIRST_FRAME" in seen
        (a.evidence / "search-log-canary.txt").write_text(
            "observed\n" if "STAGE ACTIVITY_ENTRY" in seen else "not-observed\n")
        (a.evidence / "search-stage-markers.txt").write_text("".join(
            f"stage_{stage}={int('STAGE ' + stage in seen)}\n" for stage in stages))
        (a.evidence / "search-first-frame.txt").write_text("rendered\n" if frame else "not-observed\n")
        print("SEARCH_FIRST_FRAME_PASS" if frame else "SEARCH_FIRST_FRAME_NOT_OBSERVED", flush=True)
        if not frame and current_window_focus() == "PLAYBACK_ACTIVITY":
            save_ci_player_screenshot("search-player-stalled.png")
        back_pid, before_back = back_counters()
        focus_before = current_window_focus()
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        try:
            wait_resumed(COMP, "search-route-back.txt")
        except AssertionError:
            save_ci_player_screenshot("search-delayed-back-failure.png")
            raise  # Never second-press Back or convert this failure to a pass.
        finally:
            _, after_back = back_counters(back_pid) if back_pid else (None, None)
            if before_back is None or after_back is None or any(
                after_back[label] < before_back[label] for label in back_labels
            ):
                back_evidence = "BACK_DIAGNOSTIC_UNAVAILABLE\n"
            else:
                deltas = {label: after_back[label] - before_back[label] for label in back_labels}
                back_evidence = "".join(f"{label}={deltas[label]}\n" for label in back_labels)
            try:
                (a.evidence / "search-delayed-back-markers.txt").write_text(
                    back_evidence + f"FOCUS_BEFORE={focus_before}\nFOCUS_AFTER_WAIT={current_window_focus()}\n")
            except OSError:
                print("BACK_DIAGNOSTIC_WRITE_UNAVAILABLE", flush=True)
        restored = restored_card()
        assert restored is not None, "Back after frame probe did not restore the matching search result"
        print("SEARCH_RESULT_BACK_PASS: matching result restored.", flush=True)

        # Retain the single-press early Back check, now independent of the first-frame evidence.
        tap(restored)
        wait_resumed(PLAYER, "search-route-reopen.txt")
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        try:
            wait_resumed(COMP, "search-early-back.txt")
            assert restored_card() is not None, "Early Back did not restore the matching result"
        except AssertionError:
            print("SEARCH_RESULT_EARLY_BACK_FAIL", flush=True)
            raise
        print("SEARCH_RESULT_EARLY_BACK_PASS: matching result restored.", flush=True)
        assert frame, "No first video frame after opening the actual Search result"
    finally:
        adb("shell", "rm", "-f", REMOTE)

if __name__ == "__main__":
    main()
