#!/usr/bin/env bash
set -euo pipefail
pkg=com.selfbot2004.mobtube
launcher=com.liskovsoft.smartyoutubetv2.tv.mobile.MobileActivity
activity_is() {
    timeout 6s adb shell dumpsys activity activities | grep -E "(mResumedActivity|topResumedActivity).*${pkg//./\\.}.*$1" >/dev/null
}
wait_activity() {
    local name=$1 end=$((SECONDS + ${2:-14}))
    while (( SECONDS < end )); do
        if activity_is "$name"; then return 0; fi
        sleep 1
    done
    printf 'FAIL: expected %s in foreground\n' "$name" >&2
    return 1
}
back() {
    timeout 6s adb shell input keyevent KEYCODE_BACK
    if ! wait_activity MobileActivity 6; then
        # Some player overlays consume the first Back without changing the activity.
        timeout 6s adb shell input keyevent KEYCODE_BACK
        wait_activity MobileActivity 10
    fi
    echo 'PASS: Back returned from the player to MobTube.'
}
case "${1:-}" in
  rotate)
    previous=$(timeout 6s adb shell wm user-rotation | tr -d '\r')
    trap 'if [[ "$previous" =~ ^lock[[:space:]]+([0-3])$ ]]; then timeout 6s adb shell wm user-rotation lock "${BASH_REMATCH[1]}"; else timeout 6s adb shell wm user-rotation free; fi' EXIT
    timeout 16s adb shell am start -W -n "$pkg/$launcher" >/dev/null
    for orientation in 0 1; do
      timeout 5s adb shell wm user-rotation lock "$orientation"
      sleep 1
      timeout 7s adb exec-out screencap -p | python3 -c 'import struct,sys; b=sys.stdin.buffer.read(); assert b[:8]==b"\x89PNG\r\n\x1a\n"; w,h=struct.unpack(">II",b[16:24]); assert (w<h)==(sys.argv[1]=="0"), (w,h); print("PASS: rotated screenshot",w,h)' "$orientation"
      wait_activity MobileActivity 4
    done
    ;;
  share-back)
    id=${2:-aqz-KE-bpKQ}
    [[ $id =~ ^[A-Za-z0-9_-]{11}$ ]] || exit 2
    timeout 17s adb shell am start -W -n "$pkg/$launcher" -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT "https://youtu.be/$id" >/dev/null
    wait_activity PlaybackActivity
    echo 'PASS: shared link entered player (frames not tested in this mode).'
    back
    ;;
  back)
    wait_activity PlaybackActivity 8
    back
    ;;
  *)
    echo 'Expected rotate, share-back, or back.' >&2
    exit 2
    ;;
esac
