# ModTube Dads TV

A separate, remote-first Tizen Web App for the Samsung 32-inch T4307 (2020, UE32T4307AKXXU). The phone and Digihome Android builds are separate. The TV app targets a 1280×720 interface layout with safe margins, a large focus ring, and no network traffic on startup. Samsung's 2020 generation uses Tizen 5.5 and a Chromium 69-era web engine.

## Working scope of this source candidate

- Save up to 50 public YouTube IDs or links on the local device, deduplicate them, and remove them with the remote. No account, server, or raw shared URLs in storage.
- Deliberately select a video, then **Open in YouTube** asks the TV to open the standard watch link. Which app opens it and whether playback works must be checked on the physical TV. If Tizen refuses, the app offers a manual fallback instead of silently succeeding.
- In a real HTTPS browser preview only, **Play here** requests the official YouTube iframe. It is not the packaged app's player. Samsung says packaged-app iframe interaction is not supported; do not fake the referrer, remove ads, or bypass unavailable videos. No live video or signed WGT is implied by a desktop test.

## Build and test

From repo root, run `sh scripts/verify-dads-tv.sh` and `node scripts/test-dads-tv-links.cjs`. For a local preview use `python3 -m http.server 8080 --directory tv/dads` and open localhost on the same computer. If Playwright Chromium is installed, `node scripts/test-dads-tv-remote.cjs tv/dads` exercises the UI with network blocked and a synthetic TV handoff. Read [PACKAGING.md](PACKAGING.md) for building and signing the WGT and for owner-approved physical testing.

**Not verified by source or desktop tests:** Samsung TV deployment, the real D-pad and on-screen keyboard, App Control handoff, actual video/audio, playback controls, and recovery after TV sleep. Keep the gate red until those are observed when hardware is available.

- [Exact Samsung support model](https://www.samsung.com/uk/support/model/UE32T4307AKXXU/)
- [Web engine support](https://developer.samsung.com/smarttv/develop/specifications/web-engine-specifications.html)
- [Samsung remote behavior](https://developer.samsung.com/smarttv/develop/guides/user-interaction/remote-control.html)
- [Samsung iframe restrictions](https://developer.samsung.com/smarttv/develop/faq/specifications-and-feature-support.html)
- [Official YouTube player requirements](https://developers.google.com/youtube/terms/required-minimum-functionality)
