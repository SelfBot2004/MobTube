# MobTube build and QA status

**19:00 UK checkpoint, 12 December 2026.** The next combined status checkpoint is 21:30 UK; development may continue afterward. The phone release gate is a verified Android APK. Android TV/Google TV is a later adaptive Android build; Dad’s Samsung Tizen build is a separate package and branch.

| Gate | State |
| --- | --- |
| Product review and prioritized development plan | Written |
| Phone home, search, saved items, recent history, shared video links | Source implemented, pending runtime evidence |
| Existing SmartTube playback engine wired into the mobile entry point | Source implemented, real playback not yet verified |
| ARM64 APK builds with distinct identity and valid signature | Passed on candidate `5514c28` (build, package and signature) |
| Android 34 emulator with phone-shaped screen, cutout and three buttons | Passed on f4a2fe0 in run 48989712024: install, portrait/landscape/return, Saved, share link opens player, and Back |
| Candidate phone UI, cutout, and three-button navigation | Passed on `5514c28`: portrait and landscape, controls clear of system bars, five controls at least 48 dp. |
| Public video first frame | Failed on candidate `5514c28`: player opened; no frame within 60 seconds. Home and Trending did not load. Cause not established. |
| Live search, route and return | Passed for live Blender results in run 49009122547; the direct playback gate still failed. |
| Live first frame from either entry point | Not observed via a search result or direct link in run 49010556419. Position advance, pause and seek are not verified. No release APK. |
| Real Galaxy A15 5G and Samsung system UI | Not verified remotely |
| MobTube Android TV build, same UI and remote input | Design specified; not built or verified |

[Adaptive client and Android TV acceptance](docs/ADAPTIVE_CLIENT.md)

Do not call player entry a successful playback. Keep the first stable APK separately from experimental feature batches. Add a batch only after the previous one passes; if a regression cannot be resolved promptly, revert the offending batch.

[AFK execution plan and QA gates](docs/qa/AFK_EXECUTION.md) · [Baseline build and emulator run](https://github.com/SelfBot2004/MobTube/actions/runs/48989712024)

**16:00 UK:** queued candidate `02b805b` with redacted transport, format and decoder diagnostics. The first-frame requirement is unchanged. [Candidate evidence run](https://github.com/SelfBot2004/MobTube/actions/runs/48991983216).

**16:30 UK:** candidate `0ef0f53` built again, but live video did not render. Test gate withheld the APK. [Latest emulator run](https://github.com/SelfBot2004/MobTube/actions/runs/48997008481).

**19:00 UK:** [candidate `a16c874`, run 49010556419](https://github.com/SelfBot2004/MobTube/actions/runs/49010556419) passed offline recovery, found a real Blender search result, and opened the player from that result. Neither that entry point nor the direct-link check produced a frame. The redacted artifact counted one player error without stage or typed error markers, so the cause is still unknown. No physical device was tested.

**Next phone check:** [run 49013596302](https://github.com/SelfBot2004/MobTube/actions/runs/49013596302) verifies the QA markers are present in the APK and collects only fixed, non-sensitive labels. The latest search run did not establish Back after the long no-frame wait; the prior shorter route test did. Keep Search Back separate from the frame wait in the next QA change.

**Dad’s Samsung Tizen:** [run 49013528707](https://github.com/SelfBot2004/MobTube/actions/runs/49013528707) passed host and Chrome rechecks for preserving an unreadable Saved list and requiring explicit Reset. It does not verify a signed Samsung package or playback on the physical TV.

**19:30 UK:** [phone run 49013596302](https://github.com/SelfBot2004/MobTube/actions/runs/49013596302) verified APK diagnostic markers. Search reached the real player and observed its activity marker but no first frame. Back after waiting for playback did not return to the search activity. Direct-link playback did not render and did not record the activity marker in the sampled process. Do not infer a network or codec cause. Candidate `e012aa1` tests immediate and delayed Back separately without relaxing the playback gate. No APK is being delivered.

**19:30 UK Samsung:** [run 49013628475](https://github.com/SelfBot2004/MobTube/actions/runs/49013628475) passed sustained remote-navigation simulation through 50 videos (294 steps). [Run 49016694510](https://github.com/SelfBot2004/MobTube/actions/runs/49016694510) passed fault-injected storage reads, writes and reset tests. Desktop/host tests only; no signed WGT or physical playback.

**20:00 UK:** [phone run 49016746648](https://github.com/SelfBot2004/MobTube/actions/runs/49016746648) confirmed immediate Back restores the search results, but Back after a 40-second no-frame wait did not. The search route entered the player, bound it, and requested formats. No first frame or fixed-label format failure was observed. The direct route still produced no frame. Candidate `6b401f0` builds an independent synthetic local AVC probe using the same player initializer and renderer. Probe success alone will not satisfy the live gate.

**20:00 UK Samsung:** candidate `294a8f5` distinguishes unavailable storage reads from denied writes, with both paths regression-tested in the next host run. No physical verification.

**20:30 UK:** [phone run 49019814526](https://github.com/SelfBot2004/MobTube/actions/runs/49019814526) reported a missing instrumentation APK. The later log review below identifies the earlier fixture-build failure; no local renderer result was produced.

**20:30 UK Samsung:** [optional no-install playback check](https://github.com/SelfBot2004/MobTube/blob/1f34c34b3cd5e71fdedd240307e9c7a18c6b9873/tv/dads/PACKAGING.md#optional-playback-destination-check-no-install) is documented. Actual install, Samsung watch-link handoff, video and return still need the physical TV and the owner's approval.

**21:00 UK:** Logs for [run 49019814526](https://github.com/SelfBot2004/MobTube/actions/runs/49019814526) and [run 49022557575](https://github.com/SelfBot2004/MobTube/actions/runs/49022557575) show that the hosted runner lacked `ffmpeg`. The fixture step exited before Gradle could build the instrumentation APK, so neither run tested local decoding. The phone package and emulator smoke are separate: the later one-press Back check still failed, and live first frame has not been verified. The next candidate removes the fixture’s runtime dependency on `ffmpeg`; the live release gate remains unchanged.

**21:00 UK follow-up:** [candidate `bc5d0e2`, run 49025817850](https://github.com/SelfBot2004/MobTube/actions/runs/49025817850) packages a SHA-verified synthetic AVC test fixture without requiring a runner encoder. Host decode verified 120 frames; Android instrumentation is pending. Delayed Back left the same player instance in the foreground. If it persists, use debug-only fixed labels for Back dispatch, controls consuming Back, and the existing double-Back branches. Do not change what one press means in the release test.

**21:00 UK Samsung:** branch head adds no-install documentation only after the passing [host and desktop test run](https://github.com/SelfBot2004/MobTube/actions/runs/49019758417). The remaining release step is owner-approved Samsung signing, installation and on-TV picture/sound and return testing.

**21:30 UK:** [Phone run 49025817850](https://github.com/SelfBot2004/MobTube/actions/runs/49025817850) cleared the fixture-generation blocker. The Android test APK still did not build: `processStmobileDebugAndroidTestManifest` rejected three old AndroidX test activities without explicit `android:exported`. The fixture never ran on Android. The emulator search route still produced no frame and did not return on one delayed Back press; direct-link playback also produced no frame. Next: modernize only the Android test dependencies, run the fixture and keep the live gate independent. If Back stays broken, collect fixed-label debug evidence without changing the one-press requirement. No release APK. Samsung cloud QA is paused at owner-approved on-TV testing; the hosted iMac helper work is handed off and is not a phone build dependency.

**22:00 UK:** [Candidate `20c6d16`, run 49034342471](https://github.com/SelfBot2004/MobTube/actions/runs/49034342471) updates only the mobile instrumentation dependencies and records a failed fixture build as `NOT_RUN` without skipping live playback checks. Static checks passed; emulator result pending. A separately reviewed Back trace is ready for the next candidate if needed. It would log fixed labels for event dispatch, overlay consumption and finish calls while keeping the one-press gate unchanged.

**22:30 UK:** [Run 49034342471](https://github.com/SelfBot2004/MobTube/actions/runs/49034342471) stopped before installing the app or testing the fixture: Maven Central returned HTTP 429 while resolving Gradle build dependencies. One retry of the exact job was accepted. Do not infer anything about the new test dependencies or live playback from the first attempt. If the rate limit repeats, do not rerun unchanged; switch to the prepared Back trace or inspect reliable dependency caching first.

**23:00 UK:** [Retry job 150826864859](https://github.com/SelfBot2004/MobTube/actions/runs/49034342471/job/150826864859) again hit Maven Central HTTP 429 before app assembly; the Gradle cache did not restore. Earlier green builds used a known exact cache key. The test-only Gradle changes switched the default key. Prepare one candidate that attempts the known same-repository cache as an exact fallback and adds the reviewed Back diagnostic. Do not repeat the unchanged failed run. Live playback and the local diagnostic still need runtime evidence.

**23:00 UK candidate:** [Run 49037680183 on `70f9cb0`](https://github.com/SelfBot2004/MobTube/actions/runs/49037680183) tests the exact same-repository cache fallback and adds fixed-label Back tracing. Host syntax and repeated overlay application passed; one-press assertions and navigation behavior are unchanged. Wait for this run before starting another. No live rendering or Android fixture pass verified yet.

**23:30 UK:** [Run 49037680183](https://github.com/SelfBot2004/MobTube/actions/runs/49037680183) restored the exact previous Gradle cache and built both app and instrumentation. [Evidence 16644576201](https://github.com/SelfBot2004/MobTube/actions/runs/49037680183/artifacts/16644576201) records `LOCAL_AVC_PASS`: a synthetic clip reached first frame off-screen and advanced at least 500 ms on the API 34 emulator with the app renderer/selector. This does not verify the visible player or online playback. Online search opened the player, but neither entry produced a live first frame. One delayed Back still left the original playback instance in front; none of the six fixed-label counters changed. No basis to change navigation behavior yet. Next isolate draw and key focus without logging titles or user data; keep the one-press and playback gates unchanged.

**00:00 UK, 13 December:** [Run 49043270548 on `4a870d4`](https://github.com/SelfBot2004/MobTube/actions/runs/49043270548) is running. This candidate adds test-only format lifecycle labels and records only allowlisted window-focus categories around the original single Back press. Host checks passed, including 14 focus examples, and the existing playback and one-press gates are unchanged. No release APK until live video and its controls pass.

**00:30 UK:** [Run 49043270548](https://github.com/SelfBot2004/MobTube/actions/runs/49043270548) rebuilt both APKs and verified diagnostic literals. [Emulator evidence 16646785169](https://github.com/SelfBot2004/MobTube/actions/runs/49043270548/artifacts/16646785169) confirms the local AVC test passed again. Search reached activity entry, player binding and one format request; no format value, completion, disposal, error or player handoff was observed during the wait. This does not establish why no result arrived. After one delayed Back the same player stayed resumed; six markers were unchanged and key-focus sampling returned unavailable, so no cause for Back is established. Keep live first frame and one-press Back as separate release gates.

**00:30 UK focus candidate:** [Run 49046025412 on `d0c59f1`](https://github.com/SelfBot2004/MobTube/actions/runs/49046025412) fixes the QA-only query to read the Android 14 primary display’s focus field. Twelve host cases passed; no change to what the Back key does or how many presses the test requires. The next independent improvement being evaluated is an explicit optional watch handoff, not a substitute for live in-app playback verification.

**01:00 UK:** [Run 49046025412](https://github.com/SelfBot2004/MobTube/actions/runs/49046025412) built the APKs. [Evidence 16647427000](https://github.com/SelfBot2004/MobTube/actions/runs/49046025412/artifacts/16647427000) captured the Android 14 focus query: it reports `OTHER_WINDOW` before and after one delayed Back, with six unchanged key and finish counters and the same resumed player. That category includes unrecognized app windows and does not identify an overlay or system handler. Immediate Back passed. Search and direct-link playback still did not render. No cause is established; do not alter Back based on this evidence. Retain the in-app playback gate when evaluating a separate optional official handoff.

**01:00 UK candidate:** [Run 49049010457 on `68f6b7b`](https://github.com/SelfBot2004/MobTube/actions/runs/49049010457) tests an optional, explicitly selected official YouTube handoff from a phone card. It does not change the card’s normal internal playback or Saved action. Canonical URL validation passed locally; hosted host and emulator checks are pending. Opening YouTube or a browser would not satisfy MobTube’s in-app playback gate.

**01:30 UK:** [Run 49049010457](https://github.com/SelfBot2004/MobTube/actions/runs/49049010457) passed host tests for the optional official watch route, canonical URL, malformed IDs, browser fallback, missing handler and self-loop guard. It also built the Android APK and test APK; offline search recovery and opening the player from live search still passed. [Evidence 16648966359](https://github.com/SelfBot2004/MobTube/actions/runs/49049010457/artifacts/16648966359) does not prove actual external playback. Live in-app video and return after the longer wait still failed. Next validate the More menu on Android and evaluate an explicit recovery action that does not alter the one-press gate.

**01:30 UK candidate:** [Run 49051674944 on `e122d3b`](https://github.com/SelfBot2004/MobTube/actions/runs/49051674944) tests More and Save on Android with a temporary synthetic Recent item and no external launch. The previous portrait XML measured the accessible More target at 72×48 dp; this run checks the menu and Saved persistence in the emulator. Separate player recovery review confirmed the mobile parent is already registered; validate the existing close path and restoration before considering an explicit Close player control. No in-app gate changed.
