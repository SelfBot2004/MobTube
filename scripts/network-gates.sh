#!/usr/bin/env bash
# Called AFTER baseline smoke, BEFORE hosting the candidate APK.
set -euo pipefail
mode="${MOBTUBE_NETWORK_QA:-none}"
case "$mode" in none) exit 0 ;; search|offline|both) ;; *) echo "Invalid network gate: $mode" >&2; exit 2 ;; esac
mapfile -t ready < <(adb devices | awk '$1 ~ /^emulator-/ && $2 == "device" {print $1}')
[[ ${#ready[@]} == 1 ]] || { echo "Expected exactly one ready emulator"; exit 1; }
serial="${ready[0]}"
evidence=.mobile-qa/evidence
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$evidence"
if [[ "$mode" == search || "$mode" == both ]]; then
    timeout 270s python3 "$script_dir/live_search_smoke.py" "$serial" --evidence "$evidence" | tee "$evidence/live-search.log"
fi
if [[ "$mode" == offline || "$mode" == both ]]; then
    # Don't externally SIGTERM the fault test mid-toggle. Its individual adb calls and polls have deadlines,
    # and Python gets a chance to restore the emulator's network state in its finally block.
    python3 "$script_dir/offline_smoke_v2.py" "$serial" | tee "$evidence/offline-regression.log"
fi
