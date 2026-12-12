set -euo pipefail
evidence=.mobile-qa/evidence
trap 'adb logcat -d -b crash > "$evidence/crash.txt" || true' EXIT

adb shell getprop ro.product.cpu.abilist | tee "$evidence/abilist.txt"
apks=()
for candidate in .mobile-qa/MobTube-x86_64.apk .mobile-qa/MobTube-x86.apk .mobile-qa/MobTube-universal.apk; do
  [[ ! -f "$candidate" ]] || apks+=("$candidate")
done
installed=false
for candidate in "${apks[@]}"; do
  if adb install "$candidate"; then installed=true; break; fi
done
[[ "$installed" == true ]]

adb shell wm size 1080x2340
adb shell wm density 480
adb shell cmd overlay enable-exclusive --user 0 --category com.android.internal.systemui.navbar.threebutton
adb shell cmd overlay enable-exclusive --user 0 --category com.android.internal.display.cutout.emulation.tall
adb shell cmd overlay list --user 0 | tee "$evidence/overlays.txt"
grep -Fq '[x] com.android.internal.systemui.navbar.threebutton' "$evidence/overlays.txt"
grep -Fq '[x] com.android.internal.display.cutout.emulation.tall' "$evidence/overlays.txt"
adb logcat -c

wait_resumed() {
  local activity="$1" destination="$2"
  local attempt
  for attempt in {1..20}; do
    adb shell dumpsys activity activities > "$destination"
    if grep -E "(topResumedActivity|mResumedActivity).*com\\.selfbot2004\\.mobtube.*${activity}([[:space:]}]|$)" "$destination"; then
      return 0
    fi
    sleep 1
  done
  echo "::error::Expected $activity to become foreground within 20 seconds." >&2
  return 1
}

check_ui() {
  local name="$1" rotation="$2"
  adb shell wm user-rotation lock "$rotation"
  adb shell am start -W -n "$MOBTUBE_PACKAGE/$MOBTUBE_LAUNCHER" | tee "$evidence/$name-start.txt"
  grep -Fq 'Status: ok' "$evidence/$name-start.txt"
  wait_resumed MobileActivity "$evidence/$name-activity.txt"
  local stable=false attempt
  for attempt in {1..12}; do
    # The emulator launcher can defer the display rotation until the app resumes.
    adb shell wm user-rotation lock "$rotation"
    adb exec-out screencap -p > "$evidence/$name.png"
    if python3 -c '
import struct, sys
with open(sys.argv[1], "rb") as stream:
    png = stream.read(24)
if len(png) != 24 or png[:8] != b"\x89PNG\r\n\x1a\n": sys.exit(1)
width, height = struct.unpack(">II", png[16:24])
sys.exit(0 if (width < height) == (sys.argv[2] == "0") else 1)
' "$evidence/$name.png" "$rotation"; then
      stable=true
      break
    fi
    sleep 1
  done
  if [[ "$stable" != true ]]; then
    adb shell dumpsys window displays > "$evidence/$name-display.txt"
    echo "::error::Display did not settle at rotation $rotation for $name" >&2
    return 1
  fi
  local recovered=false
  for attempt in 1 2; do
    adb shell uiautomator dump "/sdcard/$name.xml"
    adb pull "/sdcard/$name.xml" "$evidence/$name.xml"
    if [[ "$recovered" == true ]]; then break; fi
    local launcher_close
    launcher_close=$(python3 - "$evidence/$name.xml" <<'PY'
import re, sys, xml.etree.ElementTree as ET
nodes = list(ET.parse(sys.argv[1]).iter("node"))
if any(n.get("package") == "android" and n.get("text") == "Pixel Launcher isn't responding" for n in nodes):
    for n in nodes:
        if n.get("package") != "android" or n.get("text") != "Close app" or n.get("clickable") != "true":
            continue
        bounds = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", n.get("bounds", ""))
        if bounds:
            l, t, r, b = map(int, bounds.groups())
            if l < r and t < b:
                print((l+r)//2, (t+b)//2)
                break
PY
)
    if [[ ! "$launcher_close" =~ ^[0-9]+\ [0-9]+$ ]]; then break; fi
    cp "$evidence/$name.xml" "$evidence/$name-launcher-anr.xml"
    echo 'Emulator Pixel Launcher ANR intercepted; retrying MobTube once.'
    read -r x y <<< "$launcher_close"
    adb shell input tap "$x" "$y"
    adb shell am start -W -n "$MOBTUBE_PACKAGE/$MOBTUBE_LAUNCHER" | tee "$evidence/$name-retry.txt"
    grep -Fq 'Status: ok' "$evidence/$name-retry.txt"
    wait_resumed MobileActivity "$evidence/$name-activity.txt"
    adb exec-out screencap -p > "$evidence/$name.png"
    recovered=true
  done
  python3 -c '
import struct, sys, xml.etree.ElementTree as ET
name, directory, package = sys.argv[1:]
with open(f"{directory}/{name}.png", "rb") as stream:
    header = stream.read(24)
assert header[:8] == b"\x89PNG\r\n\x1a\n", "Invalid screenshot"
width, height = struct.unpack(">II", header[16:24])
assert (width < height) == (name == "portrait"), f"Wrong orientation: {width}×{height}"
tree = ET.parse(f"{directory}/{name}.xml")
assert any(x.get("package") == package and x.get("clickable") == "true"
           for x in tree.iter("node")), "No MobTube interactive UI"
' "$name" "$evidence" "$MOBTUBE_PACKAGE"
}

check_ui portrait 0
check_ui landscape 1
adb shell input keyevent KEYCODE_HOME
check_ui portrait 0

# Tap a real control from its accessibility bounds rather than fixed pixels.
python3 -c '
import re, subprocess, sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1])
nodes = list(root.iter("node"))
assert any(n.get("text") == "MobTube" for n in nodes), "Missing app header"
assert any(n.get("content-desc") == "Search videos" for n in nodes), "Missing search field"
assert any(n.get("content-desc") == "Submit search" for n in nodes), "Missing search button"
saved = next(n for n in nodes if n.get("text") == "Saved")
l, t, r, b = map(int, re.findall(r"\d+", saved.get("bounds")))
assert 0 <= l < r <= 1080 and 0 <= t < b < 2340, "Saved control outside screen"
subprocess.run(["adb", "shell", "input", "tap", str((l+r)//2), str((t+b)//2)], check=True)
' "$evidence/portrait.xml"
adb shell uiautomator dump /sdcard/saved.xml
adb pull /sdcard/saved.xml "$evidence/saved.xml"
grep -Fq 'Nothing saved yet' "$evidence/saved.xml"
adb shell input keyevent KEYCODE_BACK

# Use the shared-link entry point to test player routing and the Back transition.
# Foreground playback activity does not mean an actual video frame was produced.
adb shell am start -W -n "$MOBTUBE_PACKAGE/$MOBTUBE_LAUNCHER" \
    -a android.intent.action.SEND -t text/plain \
    --es android.intent.extra.TEXT 'https://youtu.be/aqz-KE-bpKQ'
wait_resumed PlaybackActivity "$evidence/player-activity.txt"
adb shell input keyevent KEYCODE_BACK
sleep 2
wait_resumed MobileActivity "$evidence/player-back.txt"
adb logcat -d -b crash > "$evidence/crash.txt"
if grep -F "Process: $MOBTUBE_PACKAGE" "$evidence/crash.txt"; then exit 1; fi
{
  echo "### Phone emulator smoke: passed"
  echo "Installed, launched and displayed interactive UI in both orientations with 3-button and cutout overlays."
  echo "Tapped Saved, opened the player through a shared link and navigated back."
  echo "Live search results, rendered video frames, ad delivery and a physical Samsung handset were not verified here."
} >> "$GITHUB_STEP_SUMMARY"
