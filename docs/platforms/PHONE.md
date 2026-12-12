# MobTube Phone

Target the Galaxy A15 5G first, then compact phones and wider Android windows. Produce a distinct `MobTube-Phone.apk`. Use the shared visual design at phone scale; the primary input is touch. The Samsung's notch and three-button navigation are the main acceptance case, not a hard-coded layout profile.

| Order | Phone-specific implementation | Acceptance |
|---|---|---|
| P0: browsing | One-handed bottom navigation, tall one-column feed, two-column layout when width allows, 48dp target sizes, button accessibility roles. | Home, Search, Saved and Recent remain reachable using touch, TalkBack, and at 1.3× and 2× text size; no overlap with cutout, system buttons or keyboard. |
| P0: search and sharing | Typed search, Android Share entry, link paste, retained search draft and scroll position; no prior account required to try guest use. | Search a public clip, open result, go Back to the same result list. Rotate with the keyboard open and verify no lost query or inaccessible controls. |
| P0: playback | Touch scrubbing, visible play/pause, Back, fullscreen, caption and quality entry; real network video with clear retry. | Two clips deliver visible frames and advancing clocks, pause/seek/resume visibly work, Back returns to matching result. Separately test independent local footage to isolate failures. |
| P1: commuting and battery | Separate Wi-Fi/mobile-data quality defaults, low-data thumbnails, opt-in picture-in-picture and background audio where supported, local Saved and Recent. | Switch network without restarting, verify playback and bandwidth behaviour; stale thumbnails don't trigger unnecessary network requests; clear Recent doesn't touch Saved. |
| P2: form factors | Tablet and split-screen refinements, fold/resize continuity, gesture-nav and large-text polish. | Preserve screen, query and position across window changes. Check actual handset separately from emulator. |

Start with the [current status](../../STATUS.md) and [fallbacks](../qa/DEVELOPMENT_FALLBACKS.md). No APK claims until its exact build passed mobile and live-video gates.
