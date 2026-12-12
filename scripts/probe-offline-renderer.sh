#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
apks=(upstream/smarttubetv/build/outputs/apk/androidTest/stmobile/debug/*.apk)
if (( ${#apks[@]} != 1 )); then echo "LOCAL_AVC_NOT_RUN: expected one instrumentation APK"; exit 1; fi
adb install -r "${apks[0]}" >/dev/null
out=$(adb shell am instrument -w -e class com.liskovsoft.smartyoutubetv2.tv.mobile.OfflineAvcRendererTest com.selfbot2004.mobtube.test/androidx.test.runner.AndroidJUnitRunner)
printf '%s\n' "$out"
grep -Eq 'OK \(1 test\)' <<< "$out"
echo LOCAL_AVC_PASS
