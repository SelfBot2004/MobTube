#!/usr/bin/env bash
set -euo pipefail
script="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/attest-installed-apk.sh"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
cd "$t"; mkdir -p .mobile-qa/{install,evidence} bin
printf apk >.mobile-qa/install/MobTube-arm64-debug.apk
export PATH="$PWD/bin:$PATH"
cat >bin/adb <<'ADB'
#!/usr/bin/env bash
set -eu
if [[ "$*" == get-serialno ]]; then echo emulator-5554; exit; fi
if [[ "$*" == *ro.kernel.qemu ]]; then echo 1; exit; fi
if [[ "$*" == *"pm path"* ]]; then
  printf 'package:/data/app/~~abc123==/com.selfbot2004.mobtube-xxx+/base.apk\n'
  [[ "${MODE:-pass}" != split ]] || echo package:/data/app/~~abc123==/com.selfbot2004.mobtube-xxx+/split.apk
  exit
fi
if [[ "$*" == *dumpsys* ]]; then
  if [[ "${MODE:-pass}" == x86 ]]; then echo '  primaryCpuAbi=x86'; else echo '  primaryCpuAbi=arm64-v8a'; fi
  exit
fi
if [[ "$*" == *pull* ]]; then
  if [[ "${MODE:-pass}" == different ]]; then printf wrong >"${!#}"; else printf apk >"${!#}"; fi
  exit
fi
exit 1
ADB
chmod +x bin/adb
bash "$script"
r=.mobile-qa/evidence/installed-apk-sha256.txt
[[ $(cat "$r") == "$(printf apk | sha256sum | cut -d' ' -f1)" ]]
for mode in different split x86; do
  printf stale >"$r"
  if MODE="$mode" bash "$script"; then echo "False pass for $mode"; exit 1; fi
  [[ ! -e "$r" ]]
done
