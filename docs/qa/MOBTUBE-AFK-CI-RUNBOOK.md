# MobTube AFK workstream 1: build and release

**Cutoff:** 19:30 UK time (UTC), 12 December 2026. Stop development at that point and report only verified gates. The project repository is `SelfBot2004/MobTube`; do not modify ST-FORK. Use Android 34 phone emulator with 1080×2340 at 480 dpi, three-button navigation and a tall simulated display cutout for first-pass mobile QA. It is a Galaxy A15 surrogate, not Samsung hardware.

## Latest evidence (14:56 UTC)

| Run | Commit | State / scope |
|---|---|---|
| [48987913500](https://github.com/SelfBot2004/MobTube/actions/runs/48987913500) | `c7d7aaa` | Gradle dependency resolution rejected the `stmobile` consumer because `:common` offered only existing Android flavors. APK verification and emulator were skipped. |
| [48988078295](https://github.com/SelfBot2004/MobTube/actions/runs/48988078295) | `042643e` | Retry adds `matchingFallbacks = ['stfdroid']`. Checkout, recursive submodule pin inspection, overlay and Java 17 passed; Gradle step 6 was in progress. No artifact; live log archive was not yet populated. |

Record GitHub run ID, build SHA and first failing task after each iteration. Keep `stmobile` separate and retain the pinned upstream SHA. Do not treat Job started, APK built, player activity resumed, and a decoded frame as the same evidence.

## Primary path

1. Let the current Gradle invocation finish. If it fails, read **first** actionable failure from job log and change only implicated source or CI. One change, one targeted test, one new run. Keep precise fail evidence in the handoff.
2. Confirm an APK under `:smarttubetv:assembleStmobileDebug`, signature, package `com.selfbot2004.mobtube`, sole phone launcher `com.liskovsoft.smartyoutubetv2.tv.mobile.MobileActivity`, no required Leanback feature, and native ARM64. Keep an SHA256 for the exact artifact.
3. Require installed emulator smoke: MobTube launches, three-button and tall-cutout overlays actually enabled, portrait and landscape have visible/interactive controls, Saved opens, shared link routes to the original player, and Back returns to MobTube. Screenshot/accessible UI captures should confirm search and navigation are not behind system bars.
4. **Separate functional viewing gate**: clean app, type a public search (e.g. `Big Buck Bunny Blender`), tap a visible result, verify moving rendered video and increasing play time, Back to the same results, and replay or scrub. Run at least one launch from the launcher and one accepted share link. Recheck controls in both orientations. Capture screenshots or a brief local screen recording and annotate results. No proof of service-wide ad behavior from one probe.
5. Only offer an install link when the functional viewing gate passes. Use the verified specific run artifact, not an older successful-looking branch or upstream APK. Call it debug/sideload, report emulator-only testing, and avoid claiming retail release, Samsung QA, or permanent ad-free playback.

## Exact recovery commands (GitHub CLI on an authorized computer)

```bash
REPO=SelfBot2004/MobTube
gh run list --repo "$REPO" --workflow mobile-ci.yml --limit 6 \
  --json databaseId,headSha,status,conclusion,url,updatedAt
RUN=48988078295  # replace with latest ID for the intended SHA
gh run view "$RUN" --repo "$REPO" --json headSha,conclusion,status,jobs,url
gh run view "$RUN" --repo "$REPO" --log-failed
# Only for a confirmed transient runner/transport failure on unchanged source.
gh run rerun "$RUN" --repo "$REPO" --failed
# Once the workflow exists on the default branch, start it deliberately on a ref:
gh workflow run mobile-ci.yml --repo "$REPO" --ref main
# Once the matching SHA and verification are green:
mkdir -p verified-mobtube
gh run download "$RUN" --repo "$REPO" \
  -n MobTube-arm64-debug-emulator-smoked -D verified-mobtube
(cd verified-mobtube && sha256sum -c SHA256SUMS)
```

Equivalent read-only lookup if GitHub CLI is not authenticated and the repo is public:

```bash
curl -fsS 'https://api.github.com/repos/SelfBot2004/MobTube/actions/runs?per_page=5'
curl -fsS "https://api.github.com/repos/SelfBot2004/MobTube/actions/runs/${RUN}/jobs"
curl -fsS "https://api.github.com/repos/SelfBot2004/MobTube/actions/runs/${RUN}/artifacts"
```

## Cloud fallback

Use a fresh directory and the installed Android SDK plus JDK 17. Do not touch an existing checkout with other work.

```bash
REPO=SelfBot2004/MobTube
PIN=0fa4c75120950ba951684ee9ba6b02895e449f4e
git clone "https://github.com/$REPO.git" mobtube-fallback
cd mobtube-fallback
MOB_SHA=042643e0526ef1548196951856a94f423329fd31  # replace with intended source SHA
git checkout --detach "$MOB_SHA"
git init upstream
git -C upstream fetch --depth=1 https://github.com/yuliskov/SmartTube.git "$PIN"
git -C upstream checkout --detach FETCH_HEAD
git -C upstream submodule update --init --recursive
python3 scripts/apply-mobtube.py upstream
# Set JAVA_HOME to the installed JDK 17 and ANDROID_HOME to the SDK.
sdkmanager --sdk_root="$ANDROID_HOME" 'platforms;android-34' 'build-tools;30.0.3' 'ndk;21.0.6113669'
(cd upstream && chmod +x gradlew && ./gradlew --no-daemon :smarttubetv:assembleStmobileDebug --stacktrace)
find upstream/smarttubetv/build/outputs/apk/stmobile/debug -maxdepth 1 -name '*.apk' -print
```

**Known cases:** Repeated variant rejection means inspect the first mismatching *producer* variant before changing fallbacks. A CI timeout/Gradle proxy error is not a compile error; retry one verified transient and retain pinned dependencies. APK `INSTALL_FAILED_NO_MATCHING_ABIS` on API 34 requires `x86_64` in the mobile flavor ABI filter *and* Gradle APK split list, not merely changing emulator `arch` to an unavailable image. Check `adb shell getprop ro.product.cpu.abilist` and `aapt dump badging` first. Wait for activity transitions by observing `topResumedActivity`, not fixed sleeps. If KVM is missing, release remains unverified until a compatible cloud/physical device runs the same smoke. Do not weaken package or smoke checks merely to get a green build.

## Timing

- **By 15:30:** record latest pinned build identity and first true compile/package check; fix exact blockers before adding features.
- **By 17:00:** require package checks and both emulator modes; use fallback if the runner itself has failed twice.
- **By 18:30:** exercise the independent live viewing gate and retry only with exact evidence; no release-expanding changes.
- **19:15–19:30:** clean rebuild/verification or no-link handoff. Preserve run log, checksum and what remains blocked. If live playback never passed, say specifically that the APK was withheld and that tonight's viewing should use the user's existing fallback, not a random mirror APK.
