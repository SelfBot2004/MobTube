#!/usr/bin/env bash
set -euo pipefail
pkg=com.selfbot2004.mobtube
launcher=com.liskovsoft.smartyoutubetv2.tv.mobile.MobileActivity
id=${1:-aqz-KE-bpKQ}
[[ $id =~ ^[A-Za-z0-9_-]{11}$ ]] || { echo 'Expected an 11-character public video ID.' >&2; exit 2; }
a() { timeout 8s adb "$@"; }
# Keep redacted, bounded diagnostic evidence whether the renderer gate passes or fails.
evidence=.mobile-qa/evidence
mkdir -p "$evidence"
collect_evidence() {
    local qa_pid
    qa_pid=$(a shell pidof -s "$pkg" 2>/dev/null | tr -d '\r' || true)
    if [[ $qa_pid =~ ^[0-9]+$ ]]; then
        # Count symptoms, not raw lines: private request URLs/headers and tokens must not
        # leak into the public artifact. The QA process starts without credentials anyway.
        a logcat -d --pid="$qa_pid" -v brief 2>/dev/null |
            python3 -c '
import re, sys
logs = sys.stdin.read()
patterns = {
    "dns_failure": r"UnknownHostException|Unable to resolve host|ERR_NAME_NOT_RESOLVED",
    "tls_failure": r"SSLHandshakeException|CertPathValidatorException|ERR_CERT_",
    "transport_timeout": r"SocketTimeoutException|ETIMEDOUT|ERR_TIMED_OUT",
    "http_client_error": r"HTTP (?:status )?4[0-9]{2}|response code: 4[0-9]{2}",
    "http_server_error": r"HTTP (?:status )?5[0-9]{2}|response code: 5[0-9]{2}",
    "no_matching_video_format": r"no .*format|no streams|no playable|no media item",
    "decoder_init_error": r"DecoderInitializationException|MediaCodec.*(?:ERROR|failed|exception)",
    "player_error": r"ExoPlaybackException|PlaybackException|onPlayerError",
    "renderer_first_frame": r"MobTubePlaybackQa.*FIRST_FRAME",
}
for name, pattern in patterns.items():
    print(f"{name}={len(re.findall(pattern, logs, re.IGNORECASE))}")
from collections import Counter
reasons = Counter(re.findall(r"MobTubePlaybackQa[ \t]*\([^)\n]*\)[ \t]*:[ \t]*PLAYER_ERROR type=(SOURCE|RENDERER|UNEXPECTED|REMOTE|OOM|OTHER) category=(DNS|TLS|TIMEOUT|HTTP_STATUS|HTTP_IO|FORMAT|LIVE_WINDOW|CODEC|OTHER)[ \t]*$", logs, re.MULTILINE))
for (kind, category), count in sorted(reasons.items()):
    print(f"player_error_{kind}_{category}={count}")
stages = Counter(re.findall(r"^\S/MobTubePlaybackQa[ \t]*\([^)\n]*\)[ \t]*:[ \t]*STAGE (PLAYER_BOUND|FORMAT_REQUEST|FORMAT_ERROR|FORMAT_UNPLAYABLE|FORMAT_EMPTY)[ \t]*$", logs, re.MULTILINE))
for stage, count in sorted(stages.items()):
    print(f"stage_{stage}={count}")
' > "$evidence/live-frame-symptoms.txt" || true
    fi
    a shell dumpsys activity activities | grep -E "topResumedActivity|mResumedActivity" \
        > "$evidence/live-frame-resumed.txt" || true
}
trap collect_evidence EXIT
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

