#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
files=("$ANDROID_HOME"/build-tools/*/aapt)
aapt=$(printf '%s\n' "${files[@]}" | sort -V | tail -n 1)
[[ -x "$aapt" ]]
apks=()
while IFS= read -r -d '' apk; do
    badging=$("$aapt" dump badging "$apk" 2>/dev/null) || continue
    if grep -q "^package: name='com.selfbot2004.mobtube.test'" <<< "$badging"; then
        echo "Instrumentation APK match: $(basename "$apk")"
        apks+=("$apk")
    fi
done < <(find upstream -type f -path '*/build/outputs/*' -name '*.apk' -print0)
if (( ${#apks[@]} != 1 )); then
    echo "LOCAL_AVC_NOT_RUN: expected one APK with the MobTube test package; found ${#apks[@]}"
    find upstream -type f -path '*/build/outputs/*' -name '*.apk' -printf '%f\n' | sort -u
    exit 1
fi
adb install -r "${apks[0]}" >/dev/null
out=$(adb shell am instrument -w -e class com.liskovsoft.smartyoutubetv2.tv.mobile.OfflineAvcRendererTest com.selfbot2004.mobtube.test/androidx.test.runner.AndroidJUnitRunner)
printf '%s\n' "$out"
grep -Eq 'OK \(1 test\)' <<< "$out"
echo LOCAL_AVC_PASS
