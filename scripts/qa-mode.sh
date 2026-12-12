#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mode=${1:-3s}
require_emulator() {
    [[ ${ANDROID_SERIAL:-} == emulator-* ]] || { echo 'Set ANDROID_SERIAL to a dedicated running emulator.' >&2; exit 2; }
}
code=mobtube/overlay/src/stmobile/java/com/liskovsoft/smartyoutubetv2/tv/mobile
tests=mobtube/overlay/src/testStmobile/java/com/liskovsoft/smartyoutubetv2/tv/mobile
case "$mode" in
  3s)
    timeout 3s python3 - <<'PY'
import ast, pathlib, xml.etree.ElementTree as ET
for p in pathlib.Path("scripts").glob("*.py"):
    ast.parse(p.read_text(), filename=str(p))
for p in pathlib.Path("mobtube/overlay").rglob("*.xml"):
    ET.parse(p)
p = pathlib.Path("mobtube/overlay/src/stmobile/AndroidManifest.xml")
n = "{http://schemas.android.com/apk/res/android}"
root = ET.parse(p).getroot()
assert any(x.get(n+"name") == "android.software.leanback" and x.get(n+"required") == "false" for x in root.findall("uses-feature"))
assert any(x.get(n+"name") == "android.intent.category.LAUNCHER" for x in root.findall(".//category"))
print("PASS: Python/XML syntax and phone launcher contract")
PY
    ;;
  15s)
    : "${QA_JSON_JAR:?Path to the host org.json JAR}"
    : "${QA_JUNIT_JAR:?Path to the host JUnit 4 JAR}"
    : "${QA_HAMCREST_JAR:?Path to the host Hamcrest core JAR}"
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    jars="$QA_JSON_JAR:$QA_JUNIT_JAR:$QA_HAMCREST_JAR"
    timeout 7s javac -cp "$jars" -d "$tmp" "$code"/{DiscoveryBatch,MobileLibraryRecords,WatchLink}.java "$tests"/{DiscoveryBatchTest,WatchLinkTest}.java qa/LibrarySmoke.java
    pkg=com.liskovsoft.smartyoutubetv2.tv.mobile
    timeout 4s java -cp "$tmp:$jars" org.junit.runner.JUnitCore "$pkg.DiscoveryBatchTest" "$pkg.WatchLinkTest"
    timeout 4s java -cp "$tmp:$jars" "$pkg.LibrarySmoke"
    ;;
  30s)
    require_emulator
    timeout 25s adb shell am start -W -n com.selfbot2004.mobtube/com.liskovsoft.smartyoutubetv2.tv.mobile.MobileActivity | grep -F 'Status: ok'
    timeout 5s adb shell dumpsys activity activities | grep -E '(mResumedActivity|topResumedActivity).*com\.selfbot2004\.mobtube.*MobileActivity'
    ;;
  45s)
    require_emulator
    timeout --signal=INT 45s bash scripts/phone-quick.sh rotate
    ;;
  60s)
    require_emulator
    timeout 60s bash scripts/phone-quick.sh share-back "${2:-aqz-KE-bpKQ}"
    ;;
  90s)
    require_emulator
    timeout 90s bash scripts/require-live-frame.sh "${2:-aqz-KE-bpKQ}"
    ;;
  120s)
    require_emulator
    timeout 120s bash -ec 'bash scripts/require-live-frame.sh "$1"; bash scripts/phone-quick.sh back' _ "${2:-aqz-KE-bpKQ}"
    ;;
  180s)
    require_emulator
    timeout --signal=INT --kill-after=8s 172s python3 docs/qa/offline_smoke.py "$ANDROID_SERIAL" "${@:2}"
    ;;
  *) echo "Usage: $0 {3s|15s|30s|45s|60s [video_id]|90s [video_id]|120s [video_id]|180s [--online-qa]}" >&2; exit 2 ;;
esac
