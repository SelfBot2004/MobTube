# MobTube: six workstreams and failover

**Latest timing:** 18:00 UK is the progress goal; development continues until 21:30 UK. Begin no new work at cutoff. The separate Digihome fallback stays a conditional one-off.

**AFK run window:** 15:30–21:30 UK time, 12 December 2026. The earlier slot below includes baseline preparation. This is a development cutoff, not a guarantee that all 100 roadmap items will ship. GitHub Actions runs the build and emulator checks independently of any user's phone. Keep the SmartTube and VeyTube TV baselines unchanged.

**Current scope:** [one MobTube interface](../ADAPTIVE_CLIENT.md), adapted to phone touch and Android TV D-pad with different scale, not two distinct designs. Phone is the first delivery gate. Once it passes, the TV fallback work can scaffold a separate package and test focus, OK/Back, keyboard and couch-scale layouts while preserving the same screens. Do not claim TV or Samsung Tizen support without the appropriate build and evidence. Continue scheduled development through 21:30 under the existing freeze rule.

| Stream | 15:00–16:00 | 16:00–17:30 | 17:30–21:10 | If blocked / second owner |
| --- | --- | --- | --- | --- |
| 1. Build and release | Prove pinned checkout, variant matching and signed ARM64 output | Verify package, native ABI, mobile launcher; install emulator candidate | Rebuild clean at release SHA, record checksums and exact evidence | Stream 6 diagnoses runner or job failure; stream 1 validates dependency/manifest contracts and reproducible build commands |
| 2. Home and search | Measure live results and reproduce dropped multi-batch Home | Accumulate distinct results; cancel stale searches; keep good Home results after late failure | Only after core passes: clearly labelled Trending fallback or category shortcuts | Stream 6 takes stale-response reproduction; stream 2 adds deterministic result-merging and empty/error fixtures |
| 3. Player | Prove first video frame on a fresh process; don't equate an open activity to playback | Test progress, pause/resume, seek, rotation and Back separately from network lookup | Repeat guest shared-link and search-to-play on the release candidate | Stream 1 isolates service vs runner; stream 3 runs a generated local video fixture or adds instrumentation |
| 4. Phone layout | Inspect both orientations, cutout and three-button bounds | Test keyboard open/close, rotation drafts, scrolling and larger text | Compare actual accessibility rectangles and screenshots on the release SHA | Stream 6 takes emulator layout repro; stream 4 checks resources and stages non-overlapping UI fixes |
| 5. Saved and Recent | Verify local data survives restart, is distinct per screen | Deduplicate, cap and tolerate malformed rows; preserve titles | Add and test clear-history controls if stable; check no unnecessary URL retention | Stream 2 reviews model-data handling; stream 5 prepares malformed-data fixtures and verifies operations offline |
| 6. Regression and integration | Set red/green smoke baseline with actual emulator | Exercise offline/recovery, repeat launch, stale results and player return | Run the release-gate suite and record blockers directly against exact SHA | Stream 1 takes workflow/environment issue; stream 6 runs host-testable checks and reduces failed cases |

## Two active tasks

**Latest staffing:** five contributors on MobTube and one on the [iMac build-host project](https://github.com/SelfBot2004/imac-stuff). MobTube work stays split across the two outcomes below. Use 3 for the reliability gate (player, build/engine, regression) and 2 for the shared UI (dedicated layout/accessibility and search/library), with efficiency checks built into both. The iMac is not a dependency.

Spread these responsibilities across the five MobTube contributors, combining related work where necessary: **Working build**: (1) playback and control testing; (2) regression and bug reproduction; (3) engine/build integration and fixes. **Shared UI**: (4) dedicated UI/accessibility and both device layouts; (5) search/feed/Saved/Recent behaviour; (6) performance and efficiency (startup, list work, thumbnail memory and network requests). Switch within these two outcomes as needed. Keep one owner per file, pair on blockers, and don't start a third priority.

## Transfer rules

- A reproducible blocker, or 15 minutes without useful progress, triggers a handoff. Record SHA, test command, expected/actual result and relevant log excerpt in STATUS.md or the active PR. One workstream owns a file at a time; the reviewer receives the smallest reproducible case. The original owner switches immediately to the independent fallback.
- Retry infrastructure faults once when the diagnosis justifies it. Don't keep rerunning an unchanged failing build. Compile errors, lost results, playback failures, unreachable buttons and corrupt local records outrank cosmetic additions. Land in small batches; rerun relevant gates after each batch. Revert a batch that breaks a stable candidate if it cannot be fixed in time.
- No late feature merges after 21:10 unless they resolve a release blocker and can be retested before 19:30. At cutoff, stop new fixes and report passed, failed and unverified gates.

## Release evidence

1. **Package:** signed ARM64 APK, package com.selfbot2004.mobtube, Android phone launcher, no TV requirement; record SHA and checksum.
2. **Phone:** install and launch three times; reach the actual Home/Search/Saved/Recent screens with a simulated notch and three-button nav; verify both orientations, keyboard visibility, and Back.
3. **Search and recovery:** public search returns results; search A then B never displays a late A response; Home keeps usable entries when a later batch fails. Test offline Retry and reconnect without restarting.
4. **Playback:** tap a result and prove a real first video frame plus advancing position; pause stops position, seek lands near the target, resume advances, Back returns to results. Also verify one shared link separately. Use a local rights-cleared or generated clip to distinguish player defects from service reachability; a local clip alone does not pass live playback.
5. **Local data:** Saved and Recent stay separate after restart; duplicate and bad records don't crash; playback errors do not imply success.
6. **Delivery:** Don't call a compiler result, an open player screen or a fixture-only run a live-playback pass. Clearly label emulator versus physical Galaxy A15 evidence. Share the APK only if the release gates pass.

### Workstream references

- [Build and release](MOBTUBE-AFK-CI-RUNBOOK.md)
- [Home and search](DISCOVERY_WORKSTREAM.md)
- [Playback and integrated regression](REGRESSION_PLAN.md)
- [Phone layout](PHONE_LAYOUT_QA.md)
- [Saved and Recent](LIBRARY_WORKSTREAM.md)

## 15:30 build handoff

- Build: main's baseline run 48989712024 passed package, install, round-trip rotation, Saved and player entry/Back. Candidate `work/afk-candidate` is separate and now running a stronger live-first-frame gate; check the exact head rather than launching a duplicate.
- Player/regression: require real moving video, pause stops time, seek moves position, resume restarts it and Back returns to the same results. Retry one other public clip if the service fails; a local fixture is diagnostic only. Also run offline retry, stale A-to-B results and repeat launch.
- UI/search/library: verify actual insets and 48dp controls through rotation and IME; check a slow earlier search cannot overwrite a later search, saved records survive restart, and Browse keeps usable batches on late failure. Preserve the validated baseline if candidate changes regress.
- iMac: one independent lane implements a single-command dry run, optional login helper and rollback. Build work does not depend on access to that machine.
