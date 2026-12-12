#!/usr/bin/env bash
set -uo pipefail
bash scripts/smoke-mobile.sh
smoke=$?
if ! adb shell pm path com.selfbot2004.mobtube | grep -q '^package:'; then
  echo 'QA: MobTube not installed; independent tests not run.'
  exit 1
fi
adb shell wm user-rotation lock 0
adb shell am force-stop com.selfbot2004.mobtube
MOBTUBE_NETWORK_QA=offline bash scripts/network-gates.sh
offline=$?
MOBTUBE_NETWORK_QA=search bash scripts/network-gates.sh
search=$?
bash scripts/require-live-frame.sh
frame=$?
# Diagnostic only: a local render must never stand in for live playback.
timeout 45s bash scripts/probe-offline-renderer.sh >.mobile-qa/evidence/offline-renderer.txt 2>&1
printf 'QA exit status: smoke=%s offline=%s search=%s live_frame=%s\n' "$smoke" "$offline" "$search" "$frame"
test "$smoke" -eq 0 && test "$offline" -eq 0 && test "$search" -eq 0 && test "$frame" -eq 0
