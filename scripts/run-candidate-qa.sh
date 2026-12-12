#!/usr/bin/env bash
set -uo pipefail
bash scripts/smoke-mobile.sh || exit $?
MOBTUBE_NETWORK_QA=offline bash scripts/network-gates.sh
offline=$?
MOBTUBE_NETWORK_QA=search bash scripts/network-gates.sh
search=$?
bash scripts/require-live-frame.sh
frame=$?
printf 'QA exit status: offline=%s search=%s live_frame=%s\n' "$offline" "$search" "$frame"
test "$offline" -eq 0 && test "$search" -eq 0 && test "$frame" -eq 0
