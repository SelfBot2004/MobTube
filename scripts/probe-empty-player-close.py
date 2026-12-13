#!/usr/bin/env python3
"""Run isolated empty-player Close routing on the disposable CI emulator."""
import re
import subprocess
import time

PKG = "com.selfbot2004.mobtube"
TEST = PKG + ".test"
RUNNER = TEST + "/androidx.test.runner.AndroidJUnitRunner"
CASE = "com.liskovsoft.smartyoutubetv2.tv.mobile.EmptyPlayerCloseRoutingTest"
ADB_ERRORS = (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired)


def adb(*cmd, timeout=8):
    return subprocess.check_output(["adb", *cmd], text=True, timeout=timeout, stderr=subprocess.DEVNULL)


def close_failure_class(out):
    """Only publish known, fixed labels; avoid raw emulator or instrumentation text."""
    # Only expose a tightly matched diagnostic payload, never arbitrary instrumentation output.
    detail = re.search(r"Orientation timeout: (?:MobileActivity|PlaybackActivity), required=[12], "
                       r"(?:unavailable|configuration=[0-9]+, width=[0-9]+, height=[0-9]+, "
                       r"rotation=-?[0-9]+, requested=-?[0-9]+)", out)
    if detail:
        return detail.group()
    known = (
        ("UiAutomation rejected the landscape rotation request", "rotation request rejected"),
        ("Player status or navigation bar not visible", "player system bars not visible"),
        ("Incorrect player orientation for touch probe", "orientation mismatch"),
        ("No unique enabled Close player button in the focused app", "button not uniquely visible"),
        ("Close player target smaller than 48dp", "button under 48dp"),
        ("Close player target overlaps system bars or the cutout", "button outside safe area"),
        ("Close player touch could not be injected", "touch injection failed"),
        ("Close must return to original phone Activity", "wrong return activity"),
        ("Phone draft missing after Close", "search draft not restored"),
        ("Empty player still exists after Close", "player not destroyed"),
        ("Expected resumed PlaybackActivity", "player not resumed"),
        ("Expected resumed MobileActivity", "phone screen not resumed"),
        ("Expected original phone Activity resumed", "wrong initial phone activity"),
        ("Phone search field missing", "search field not found"),
        ("Network appeared", "network guard failed"),
        ("Test requires a disconnected emulator", "network guard failed"),
        ("Cannot verify that this emulator is offline", "network guard unavailable"),
    )
    for phrase, label in known:
        if phrase in out:
            return label
    return "instrumentation did not report one passing test"


def main():
    devices = [line.split() for line in adb("devices").splitlines()[1:] if line.strip()]
    if len(devices) != 1 or len(devices[0]) != 2 or devices[0][1] != "device" or not re.fullmatch(r"emulator-\d+", devices[0][0]):
        print("EMPTY_PLAYER_CLOSE_NOT_RUN: dedicated emulator required")
        return
    serial = devices[0][0]

    def shell(*cmd, timeout=8):
        return adb("-s", serial, "shell", *cmd, timeout=timeout)

    if shell("getprop", "ro.kernel.qemu").strip() != "1":
        print("EMPTY_PLAYER_CLOSE_NOT_RUN: emulator identity not verified")
        return
    if not any(line.startswith("package:") for line in shell("pm", "path", TEST).splitlines()):
        print("EMPTY_PLAYER_CLOSE_NOT_RUN: instrumentation APK unavailable")
        return
    prior = {key: shell("settings", "get", "global", key).strip() for key in ("wifi_on", "mobile_data")}
    if any(value not in {"0", "1"} for value in prior.values()):
        print("EMPTY_PLAYER_CLOSE_NOT_RUN: network state cannot be restored safely")
        return

    result = "EMPTY_PLAYER_CLOSE_NOT_RUN: disconnected emulator could not be verified"
    cleanup_failed = False
    prior_rotation = None
    try:
        shell("am", "force-stop", PKG)
        shell("svc", "wifi", "disable")
        shell("svc", "data", "disable")
        for _ in range(10):
            dump = shell("dumpsys", "connectivity")
            if re.search(r"^\s*Active default network:\s*none\s*$", dump, re.MULTILINE):
                break
            time.sleep(0.5)
        else:
            return
        result = "EMPTY_PLAYER_CLOSE_NOT_PASSED: instrumentation did not report one passing test"
        out = shell("am", "instrument", "-w", "-e", "class", CASE + "#closeReturnsToSameMobileActivity", RUNNER, timeout=45)
        if re.search(r"^OK \(1 test\)\s*$", out, re.MULTILINE):
            result = "EMPTY_PLAYER_CLOSE_PASS: same mobile Activity and draft; empty player destroyed"
        print(result)
        result = "EMPTY_PLAYER_CLOSE_TOUCH_NOT_PASSED: instrumentation did not report one passing test"
        out = shell("am", "instrument", "-w", "-e", "mobtube_close_orientation", "portrait", "-e", "class",
                    CASE + "#tappingVisibleCloseReturnsToSameMobileActivity", RUNNER, timeout=45)
        if re.search(r"^OK \(1 test\)\s*$", out, re.MULTILINE):
            result = "EMPTY_PLAYER_CLOSE_TOUCH_PASS: visible 48dp button; same mobile Activity and draft; player destroyed"
        else:
            result = "EMPTY_PLAYER_CLOSE_TOUCH_NOT_PASSED: " + close_failure_class(out)
        print(result)
        # Independent compositor fixture in the already verified disconnected phase.
        # It neither changes the Close outcome nor emits any type of live receipt.
        try:
            visible = shell("am", "instrument", "-w", "-e", "class",
                            "com.liskovsoft.smartyoutubetv2.tv.mobile.VisibleOfflineAvcTest",
                            RUNNER, timeout=45)
            if re.search(r"^OK \(1 test\)\s*$", visible, re.MULTILINE):
                print("LOCAL_AVC_VISIBLE_PASS: pinned offline frame composited and position advanced")
            else:
                print("LOCAL_AVC_VISIBLE_NOT_PASSED: instrumentation did not report one passing test")
        except ADB_ERRORS:
            print("LOCAL_AVC_VISIBLE_NOT_PASSED: instrumentation command failed")
        finally:
            shell("am", "force-stop", PKG)
        result = "EMPTY_PLAYER_CLOSE_LANDSCAPE_NOT_RUN: emulator rotation state cannot be restored safely"
        rotation = shell("settings", "get", "system", "user_rotation").strip()
        automatic = shell("settings", "get", "system", "accelerometer_rotation").strip()
        if rotation not in {"0", "1", "2", "3"} or automatic not in {"0", "1"}:
            return
        prior_rotation = ("free",) if automatic == "1" else ("lock", rotation)
        result = "EMPTY_PLAYER_CLOSE_LANDSCAPE_NOT_PASSED: instrumentation did not report one passing test"
        shell("wm", "user-rotation", "lock", "1")
        out = shell("am", "instrument", "-w", "-e", "mobtube_close_orientation", "landscape", "-e", "class",
                    CASE + "#tappingVisibleCloseReturnsToSameMobileActivity", RUNNER, timeout=45)
        if re.search(r"^OK \(1 test\)\s*$", out, re.MULTILINE):
            result = "EMPTY_PLAYER_CLOSE_LANDSCAPE_PASS: visible 48dp button; same mobile Activity and draft; player destroyed"
        else:
            result = "EMPTY_PLAYER_CLOSE_LANDSCAPE_NOT_PASSED: " + close_failure_class(out)
    except ADB_ERRORS:
        if result.startswith("EMPTY_PLAYER_CLOSE_LANDSCAPE_"):
            result = "EMPTY_PLAYER_CLOSE_LANDSCAPE_NOT_PASSED: emulator or instrumentation command failed"
        elif result.startswith("EMPTY_PLAYER_CLOSE_TOUCH_"):
            result = "EMPTY_PLAYER_CLOSE_TOUCH_NOT_PASSED: emulator or instrumentation command failed"
        else:
            result = "EMPTY_PLAYER_CLOSE_NOT_PASSED: emulator or instrumentation command failed"
    finally:
        try:
            shell("am", "force-stop", PKG)
        except ADB_ERRORS:
            # Don't reconnect the disposable emulator if the test app could still be active.
            cleanup_failed = True
        else:
            if prior_rotation is not None:
                try:
                    shell("wm", "user-rotation", *prior_rotation)
                except ADB_ERRORS:
                    cleanup_failed = True
            for setting, service in (("wifi_on", "wifi"), ("mobile_data", "data")):
                try:
                    shell("svc", service, "enable" if prior[setting] == "1" else "disable")
                except ADB_ERRORS:
                    cleanup_failed = True
        print(result)
        if cleanup_failed:
            print("EMPTY_PLAYER_CLOSE_CLEANUP_WARNING: emulator state restoration incomplete")


if __name__ == "__main__":
    try:
        main()
    except ADB_ERRORS:
        print("EMPTY_PLAYER_CLOSE_NOT_RUN: emulator preflight failed")
