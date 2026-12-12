# ModTube Home TV: Digihome

Target **Digihome 50T21UHDA / Android TV 11** and the user's normal remote. Keep source under `tv/home/` and produce `ModTube-Home-TV.apk` with its own package and build lane. Reuse the phone screen designs/tokens at living-room scale without making the phone app depend on TV code. This is the last fallback, after the phone development window and the separate no-interaction check.

| Order | Digihome-specific implementation | Acceptance |
|---|---|---|
| H0: install | Dedicated Android TV launcher tile, banner, landscape and no required touchscreen. Check exact supported CPU ABI on hardware, or label emulator-only. | Install on Android TV 11 test environment and launch from Apps without mouse, touch, pairing or phone. Existing VeyTube and MobTube Phone remain installed. |
| H0: remote navigation | D-pad focus on the same Home, Search, Saved, Recent and player screens; obvious focused and selected states; deterministic widget-to-grid movement. | Up/down/left/right/OK/Back/Home alone reach every important control. Back returns to the original row/card and eventually the launcher; no focus trap on a retry dialog. |
| H0: playback | Remote play/pause, predictable left/right seek, readable subtitles/quality controls, Android TV keyboard for search. Support key repeats without runaway seeking. | Open two public clips, prove frames/clock, pause/seek/resume and Back. Hold an arrow, unplug/reconnect a remote where practicable, and confirm playback stays stable. |
| H1: living-room polish | Couch-size type and focus ring, safe screen margins, TV-friendly rows, optional quality presets for slow vs wired connections, no dependence on coloured/media keys. | Check edge clipping at 720p and 1080p interface modes, readable text from couch distance on device, and useful low-memory/network error recovery. |
| H2: practical extras | Opt-in large captions, quick queue and explicit autoplay, optional device-local favourites and history. | Test with D-pad only; don't introduce phone coupling or accidental playback on startup. |

[Android TV setup](https://developer.android.com/training/tv/get-started/create) · [Remote and Back navigation](https://developer.android.com/training/tv/get-started/navigation). Do not call Digihome hardware verified without a test on the actual set.
