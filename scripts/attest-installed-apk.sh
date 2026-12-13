#!/usr/bin/env bash
set -euo pipefail
apk=.mobile-qa/install/MobTube-arm64-debug.apk
receipt=.mobile-qa/evidence/installed-apk-sha256.txt
pkg=com.selfbot2004.mobtube
rm -f -- "$receipt"
[[ -s "$apk" ]] || exit 1
# One currently connected emulator, not a handset or stale device.
serial=$(adb get-serialno)
[[ "$serial" =~ ^emulator-[0-9]+$ && "$(adb -s "$serial" shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
paths=$(adb -s "$serial" shell pm path --user 0 "$pkg" | tr -d '\r')
[[ "$paths" =~ ^package:/data/app/[a-zA-Z0-9._/+=~-]+/base\.apk$ ]] || {
  echo 'Installed package is not one base APK.' >&2
  exit 1
}
info=$(adb -s "$serial" shell dumpsys package "$pkg" | tr -d '\r')
mapfile -t abi < <(grep -E '^[[:space:]]*primaryCpuAbi=' <<< "$info" || true)
[[ ${#abi[@]} == 1 && "${abi[0]//[[:space:]]/}" == primaryCpuAbi=arm64-v8a ]] || {
  echo 'Installed package did not select ARM64.' >&2
  exit 1
}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
adb -s "$serial" pull "${paths#package:}" "$tmp/base.apk" >/dev/null
cmp -s -- "$apk" "$tmp/base.apk" || {
  echo 'Installed package bytes differ from delivery candidate.' >&2
  exit 1
}
sum=$(sha256sum -- "$tmp/base.apk")
printf '%s\n' "${sum%% *}" > "$receipt"
echo 'Exact delivery candidate bytes and ARM64 ABI verified in emulator.'
