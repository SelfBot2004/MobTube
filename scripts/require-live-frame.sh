#!/usr/bin/env bash
set -euo pipefail
pkg=com.selfbot2004.mobtube
launcher=com.liskovsoft.smartyoutubetv2.tv.mobile.MobileActivity
id=${1:-aqz-KE-bpKQ}
[[ $id =~ ^[A-Za-z0-9_-]{11}$ ]] || { echo 'Expected an 11-character public video ID.' >&2; exit 2; }
a() { timeout 8s adb "$@"; }
a shell am force-stop "$pkg"
a logcat -c
timeout 20s adb shell am start -W -n "$pkg/$launcher" -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT "https://youtu.be/$id" >/dev/null
deadline=$((SECONDS + 60))
while (( SECONDS < deadline )); do
    pid=$(a shell pidof -s "$pkg" 2>/dev/null | tr -d '\r' || true)
    if [[ $pid =~ ^[0-9]+$ ]]; then
        log=$(a logcat -d --pid="$pid" -v brief -s 'MobTubePlaybackQa:I' '*:S' 2>/dev/null || true)
        if grep -Eq 'MobTubePlaybackQa.*: FIRST_FRAME[[:space:]]*$' <<< "$log"; then
            echo 'PASS: selected live clip rendered a video frame in a fresh MobTube process.'
            exit 0
        fi
    fi
    sleep 2
done
echo 'FAIL: no renderer first-frame event after launching a public clip. This does not distinguish network/service from player failure.' >&2
exit 1
