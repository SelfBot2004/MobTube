#!/usr/bin/env bash
set -uo pipefail
rm -f .mobile-qa/evidence/installed-apk-sha256.txt .mobile-qa/live-controls.json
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
if [[ "${MOBTUBE_AVC_BUILD_OUTCOME:-success}" == success ]]; then
  timeout 45s bash scripts/probe-offline-renderer.sh >.mobile-qa/evidence/offline-renderer.txt 2>&1
  renderer=$?
  if (( renderer != 0 )); then
    printf 'LOCAL_AVC_NOT_PASSED: probe exited %s\n' "$renderer" >>.mobile-qa/evidence/offline-renderer.txt
  fi
else
  echo 'LOCAL_AVC_NOT_RUN: instrumentation APK build failed' >.mobile-qa/evidence/offline-renderer.txt
fi
# Independent Close routing check, after the original Back/live and local AVC checks.
# It installs nothing, uses the same test APK if present, and never changes release gates.
python3 scripts/probe-empty-player-close.py >.mobile-qa/evidence/empty-player-close.txt
# Attest after controls/diagnostics so the receipt covers the package that remained installed.
bash scripts/attest-installed-apk.sh
identity=$?
printf 'QA exit status: smoke=%s offline=%s search=%s live_frame=%s installed_identity=%s\n'   "$smoke" "$offline" "$search" "$frame" "$identity"
test "$smoke" -eq 0 && test "$offline" -eq 0 && test "$search" -eq 0 && test "$frame" -eq 0 && test "$identity" -eq 0
