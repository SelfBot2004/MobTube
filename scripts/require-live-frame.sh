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
tagged_logs() { a logcat -d --pid="$1" -b main -v raw -s 'MobTubePlaybackQa:V' '*:S'; }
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
' > "$evidence/live-frame-symptoms.txt" || true
        if logs=$(tagged_logs "$qa_pid" 2>/dev/null); then
            printf '%s\n' "$logs" | python3 -c '
import re, sys
from collections import Counter
lines = Counter(line.strip() for line in sys.stdin)
print("log_capture=ok")
for stage in ("ACTIVITY_ENTRY", "PLAYER_BOUND", "FORMAT_REQUEST", "FORMAT_ERROR", "FORMAT_UNPLAYABLE", "FORMAT_EMPTY",
              "FORMAT_COMPLETED", "FORMAT_DISPOSED", "FORMAT_VALUE", "FORMAT_NO_TARGET", "FORMAT_HANDOFF"):
    count = lines["STAGE " + stage]
    print(f"stage_{stage}={count}")
print("first_frame=" + str(lines["FIRST_FRAME"]))
pattern = re.compile(r"PLAYER_ERROR type=(SOURCE|RENDERER|UNEXPECTED|REMOTE|OOM|OTHER) category=(DNS|TLS|TIMEOUT|HTTP_STATUS|HTTP_IO|FORMAT|LIVE_WINDOW|CODEC|OTHER)")
for line, count in sorted(lines.items()):
    match = pattern.fullmatch(line)
    if match:
        print(f"player_error_{match[1]}_{match[2]}={count}")
' > "$evidence/live-frame-markers.txt"
        else
            printf 'log_capture=failed\n' > "$evidence/live-frame-markers.txt"
        fi
    else
        printf 'log_capture=no-process\n' > "$evidence/live-frame-markers.txt"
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
        log=$(tagged_logs "$pid" 2>/dev/null || true)
        if grep -Fxq 'FIRST_FRAME' <<< "$log"; then
            echo 'PASS: selected live clip rendered a video frame in a fresh MobTube process.'
            exit 0
        fi
    fi
    sleep 2
done
echo 'FAIL: no renderer first-frame event after launching a public clip. This does not distinguish network/service from player failure.' >&2
exit 1
