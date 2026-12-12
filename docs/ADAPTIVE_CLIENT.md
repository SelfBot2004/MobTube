# MobTube adaptive client

MobTube is a standalone custom YouTube client for Android phones and Android TV/Google TV, independent of Veylora and the existing VeyTube release. Its phone and TV builds use the **same interface and screen model**. Scale, columns, available controls and input affordances adapt; the product does not split into two designs.

## Shared by design

- Same branding, colour tokens, type hierarchy, screen names, navigation order, card content, player control order, and error/empty/retry states.
- Shared screen state and video/feed interfaces. Keep the upstream video/service integration behind an adapter so changes there don't leak into search, library or layout code. Keep input and display capabilities separate from services and saved data.
- Add customization progressively: local text/size scale and feed density, preferred video quality for Wi-Fi vs mobile data, themes and caption appearance. A reset returns preferences to sensible local defaults.

## Same UI, different scale

| Environment | Layout behaviour | Acceptance |
| --- | --- | --- |
| Compact phone | One column; compact navigation; touch and keyboard | Search field, player controls and Back remain visible/reachable beside cutouts, IME and either system navigation mode |
| Wide phone/tablet | Same elements scaled and arranged using available window width and height; no forced orientation | Rotate, resize, split-screen and change font size without clipped controls or losing the active screen |
| Foldable | Same window-based sizing; keep critical controls clear of any separating hinge | Transition between cover and inner displays without resetting search or playback |
| Android TV / Google TV | Same navigation destinations, tokens, cards and player controls, scaled for couch viewing and safe edges | Every action reachable using D-pad/OK/Back; visible focus; no focus traps; return restores previous selection, including with keyboard shown |

Use [Android window size classes](https://developer.android.com/develop/ui/views/layout/use-window-size-classes) and [fold guidance](https://developer.android.com/develop/adaptive-apps/guides/foldables/make-your-app-fold-aware). Prefer capability checks and system insets, not hard-coded device names or a universal bitmap scale factor.

## Build and QA order

1. **Current phone gate:** Android 8.0+ (API 26 minimum declared in the candidate), test ARM64, Galaxy A15-shaped emulator with Samsung-style three-button navigation and a simulated notch, both orientations, then live search and playback. Confirm actual Galaxy A15 hardware separately.
2. **Android TV build:** Separate Android package and launcher using the same visual tokens and screen models. Confirm remote focus movement and restoration on a TV emulator before claiming compatibility on hardware. Don't change ST-FORK or substitute the old TV UI for the shared design. This does not mean a Tizen TV can install the APK.
3. **Broaden compatibility:** add compact/large emulation and fold/unfold, gesture navigation, larger text, an older Android device or emulator, and low-memory behaviour. Additional CPU architectures and [16 KB page-size support](https://developer.android.com/guide/practices/page-sizes) need separate build and launch verification where native dependencies are used.
4. **Packaging:** run phone and TV jobs separately so the mobile build cannot be blocked by a TV regression. Mark compatibility by verified OS, architecture, input and form factor. Never label every Android device supported before evidence exists.

## Repository and APK separation

- `phone/`: handset launcher, handset scale, touch/IME and phone build entry point. The current phone overlay remains buildable until any path migration is tested.
- `tv/home/`: **ModTube Home TV**, Android TV launcher, couch scale, D-pad focus and build entry point for the Digihome Android TV 11.
- `tv/dads/`: **ModTube Dads TV**, a separate Samsung target. Confirm exact model and OS before scaffolding or promising installation. A Tizen set does not install Android APKs.
- `shared/`: common screen models, UI components and visual tokens, playback and feed interfaces.
- Android outputs: `MobTube-Phone.apk` and `ModTube-Home-TV.apk`, distinct application IDs and build/release lanes. Neither should replace the other or VeyTube. Keep any future Dads TV output separate and in the format its confirmed platform supports.
