# Phone and Samsung TV: six-lane development workflow

The two release tracks stay independent. The phone is an ARM64 Android APK on `work/afk-candidate`; the Samsung 2020 T4307 is a Tizen WGT on `work/modtube-dads-tv` under `tv/dads/`. Never use a pass on one as evidence for the other; do not alter Digihome or VeyTube. Use exact source SHA, disposable test inputs, owner-approved physical tests and separate release artifacts.

| Lane | First job | Independent fallback when blocked | Hand back with |
| --- | --- | --- | --- |
| 1 · Phone playback and build | Repro live public clip from share and search; isolate request, playable formats, decoder and render; then advance, pause, seek, resume and Back | Local generated H.264 decoder fixture and bounded synthetic provider failures; verify APK identity, ABI, signature and clean install | First-frame evidence or exact failure category, controls results and signed APK checksum only after release gate |
| 2 · Phone layout and input | Portrait/landscape, keyboard action and tap, notch, three-button navigation and accessible touch targets | Back/IME/rotation race, large font and small viewport simulations; retain query and focus across rotation | Screenshot/XML or terminal assertion at exact viewport and build |
| 3 · Phone discovery and reliability | Actual Search card → player → Back to same results, retry, offline saved items and process restart | Stale replies, partial feeds, duplicate data, malformed saves, timeout and rapid page-switch fixtures | Fault scenario, expected state, actual state, targeted fix and regression result |
| 4 · TV design and remote | Main 720p layout, D-pad focus, OK, Back/exit, keyboard and saved-list scroll | Simulate 0, 1, 12 and 50 items; overscan, larger labels and rapid inputs; validate fallback and optimal focus targets | Chromium test plus screenshot/rects, older-engine compatibility notes; clearly mark real remote untested |
| 5 · TV library and handoff | Strict official links, persistent deduplication and explicit Play/Open action; no startup network | Corrupt/denied/full storage, unsupported handler, late callbacks, rejected links; test exact manually usable watch URL | Local-state/privacy proof and handoff simulation; actual picture/sound on hardware remains separate |
| 6 · TV packaging and compatibility | Validate exact runtime inventory, Tizen 5.5 manifest, signing guide; later verify signed WGT on consenting owner’s device | Host/device readiness matrix, unsigned source reproducibility, signature fixture rejection and offline QA | Artifact hash and verification level; no cert/DUID in Git, chat, or CI artifacts |

## Work loop

1. At a checkpoint read latest commits, workflow jobs/artifacts and open failure list. Pick the highest-impact reproducible bug in each lane. One owner per path; identify a second reviewer and leave the other platform moving.
2. A handoff states target, exact base SHA, files, observed failure, next test and fallback. Keep changes small. Pair a blocker to its second owner while the original owner works on a separate fallback. Do not leave a lane blocked waiting on an unrelated release.
3. Reproduce with a failing test first when practical. Run cheap tests before hardware/emulator tests. A timed-out test is not a pass. Never retry an unchanged deterministic failure; only retry once for documented transient runner fault, otherwise improve evidence or patch a cause.
4. Root reviews and integrates one scoped batch per branch. Avoid duplicate workflow runs. Candidate gate must remain red if any required step fails. Record commit SHA, workflow/run and device or simulation type, pass/fail/skip, owner, blocker and one next action. Revert only the offending batch if it regresses the baseline.
5. While a build runs, work on another independent scenario or expand a validated test. When the release gates are green, implement one useful extra in a small batch and retest; when blocked, pick the next simulation instead of adding unrelated UI. Never claim all workers are constantly running: each wave is finite.

## QA ladder and simulations

- **3–15 s · commit gate:** JS/Python/shell syntax, manifest and packaging inputs, strict URL/ID matrix, local storage bounds, source integrity, known status text and accessibility contracts.
- **15–45 s · fast regression:** load/reload, navigation and focus, duplicate/remove/re-add, rotated phone layout, visible controls, back stack and app routing; seeded removable fixtures, no live result assumed.
- **45–90 s · failure simulation:** airplane/no network, timeouts, empty/partial feeds, denied/full storage, stale callbacks after switching videos, duplicate fast taps, keyboard hides Search, TV popup/handler missing, Back during a modal or load.
- **90–180 s · integrated scenario:** fresh launch, process death/restart, long Saved list and remote scroll, rapid rotate/back/submit, store recovery, browser no-network check, exact first-frame/pause/seek/resume tests on a reachable public clip.
- **Longer optional stress:** multiple cold launches, 50-entry TV list, 80-entry phone list where applicable, deterministic seeds and resource snapshots; veto increases that do not catch a likely failure. Measure a test case, not time burned.

## Readiness, release and device checks

- **Phone:** signed ARM64 package, install/launch, portrait/landscape and inset/IME checks, real public search with selectable card and Back to results, actual video frames and time advancing, pause/seek/resume, offline retry and bounded failure. Emulator results are not a Galaxy A15 hardware claim.
- **Samsung:** desktop/simulated D-pad and persistence, then separately a signed WGT installed by consent, cold start, actual remote and on-screen keyboard, verified official handoff, picture **and** sound, Back and reopening Saved. Packaged UI does not fake an interactive YouTube iframe.
- **No authorization or equipment:** continue independent host and simulation work while it produces new evidence. When only owner-approved hardware/credentials can advance it, record that gate and ask once, not every cycle. Never publish or send an unverified APK/WGT as a working build.

Useful extras after core success: phone clear-history with confirmation, explicit playback error and recovery affordances, faster restore of long lists; TV fixed test-video title, better local-only display labels, help panel that can be traversed entirely by remote. Keep disabled/experimental options out of a release build until tested.
