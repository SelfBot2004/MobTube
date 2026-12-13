# MobTube and ModTube app development queue

Updated 13 December 2026. This queue covers app variants only. Status labels describe observed evidence, not a promise of ongoing unattended builds.

## MobTube Android phone

Baseline: `work/afk-candidate` at `e12dcdea5dd2ac0c71124a592eb11f8f143a0c11` ([emulator job](https://github.com/SelfBot2004/MobTube/actions/runs/49125136598/job/151115056138)). Verified: APK build and installed-byte identity; portrait/landscape; compact cards and menus; Saved recovery; live Search → player → Back; separate offline decode. Live first frame did not appear. No verified release APK.

- [ ] P0: Keep phone release closed until the exact build produces a live in-app frame, advances content, pauses, seeks and returns to Search. Retain the install-byte and release-receipt checks.
- [ ] P0, awaiting product decision: An optional official YouTube player needs separate approval and may display ads. Do not implement or enable it in this lane until approved. Use the real app identity and documented minimum viewport; errors and refusals must not cause automatic retries or external handoffs.
- [ ] P1: Exercise an actual larger font setting and narrow landscape viewport; verify input, video actions and the Back target remain readable and reachable.
- [ ] P1: Test long titles and real media thumbnails in the compact card layout; compare cropping and legibility against current offline screenshots.
- [ ] P1: Add app-state coverage for rotation during load, keyboard dismissal, interrupted lookup and reopening a different result.
- [ ] P2: Revisit empty Home only if screenshots or measurements establish a problem; retain Search, Retry and the verified Saved shortcut. Do not fake a recommendation feed.
- [ ] P2: Document Android compatibility by tested OS, ABI, form factor and nav mode; distinguish emulator from physical device results.

## ModTube Dad’s Samsung TV

Baseline: `work/modtube-dads-tv`; Samsung UE32T4307AKXXU, Tizen web package, not an APK. Desktop/host tests do not establish TV install, remote, or playback. The packaged app uses an explicit official watch-link handoff. No physical device or certificate changes in the automated lane.

- [x] P1: Keep remote focus off the input when removing the last saved row or confirming reset. Add fake-DOM and desktop-browser test cases for neutral focus and deliberate Back.
- [x] P1: Prevent a stale session overwriting an already changed Saved list; keep local edits temporary and explain reopening. Guard is a snapshot check, not a cross-process transaction.
- [ ] P1: Extend offline tests for watch-link success, failure, and returning after an app visibility change without moving focus off the originating route.
- [ ] P1: Validate keyboard-dismissal and large-text contrast in the browser surrogate; do not call it Samsung keyboard support.
- [ ] P1: Preserve stable IDs and only packaged files. Test archive layout, signature-file presence, version and checksum without claiming cryptographic signing.
- [ ] P0, owner-operated: Use the authorised Samsung certificate profile and confirm the matching TV is permitted. Keep DUID, credentials and private signing material local.
- [ ] P0, owner-approved: Verify cold launch, D-pad/OK/Back, Samsung keyboard, Saved persistence, actual picture and sound through the official handoff, and focus on return. Check offline fallback separately.
- [ ] P2: Record any physical overscan or handler mismatch; fix based on reproducible observations rather than model-only assumptions.

## ModTube Home Digihome Android TV

No independent APK or tested implementation yet. Keep the phone gate and separate packaging order from [adaptive client design](ADAPTIVE_CLIENT.md). Prep is not a claim that Home TV development or installation is complete.

- [ ] P1 prep: Pin Digihome 50T21UHDA / Android TV 11 acceptance and establish a remote-only route map (cold start → Saved → video action → Back).
- [ ] P1 prep: Define offline fixtures for focus grid, empty/error states, long lists and large text. Keep keys and signing separate from phone, VeyTube and Tizen.
- [ ] P1 after phone gate: Start a distinct work branch and TV module/application ID, installer and CI. Do not touch phone manifests or TV launcher settings.
- [ ] P1 after phone gate: Reuse visual tokens and local screen state, scale for seated viewing, and test visible D-pad focus and restoration across routes and dialogs.
- [ ] P0 release check: Confirm installed bytes match the signed TV APK and run remote-only navigation and authorised playback on a TV emulator. Verify actual Digihome compatibility separately before claiming it.
- [ ] P2: Assess startup, thumbnails, memory and network on the TV profile only after navigation and playback pass.

Never rerun an unchanged deterministic failure just to refresh a status timestamp. One active candidate per variant; no changes to main, distribution or physical settings in this batch.
