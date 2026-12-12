# ModTube Dads TV: Samsung

The exact Samsung model and OS are not confirmed. Keep this separate under `tv/dads/`; it is not part of the Digihome fallback or the phone deadline. Record the model code from the label or TV's About/support screen, then check [Samsung's model/platform table](https://developer.samsung.com/smarttv/develop/specifications/tv-model-groups.html).

| Order | Samsung-specific implementation | Acceptance |
|---|---|---|
| D0: compatibility | Identify model, available input/mirroring, firmware and platform. If it is Tizen and a supported TV-app route is available, scope a separate web client and its signed platform package. Don't assume Android APK installation. | Confirm platform and a supported installation/development path before calling it buildable. Use mirroring or a supported HDMI Android device if native installation isn't practical. |
| D1: same UI, light rendering | Carry the same navigation, colours, and card/player layout into the platform's supported rendering stack. Minimize animation, thumbnail memory and prefetch on older TVs. | Navigate with the Samsung remote; maintain contrast and visible focus; cap image allocation and scroll without losing selection. |
| D1: input | Map D-pad, OK and Return/Back; optional media buttons only when actually available; remote keyboard for Search. | Core flows work using just basic remote buttons. Return closes the player overlay before exiting content and restores the previous grid selection. |
| D1: playback proof | Start with one compatible rights-cleared test clip, verify renderer and audio, then test a lawful supported public source, captions and network retry. | Visible frame and advancing clock, pause/seek/resume, stable return, and reliable restart after standby. If the service/platform cannot support playback, document the limit rather than claim parity. |
| D2: practical extras | Optional low-data mode, larger subtitles, remember last screen, conservative autoplay, simple mirroring setup guide if needed. | Run on the actual Samsung before claiming compatibility; emulator success alone doesn't pass. |

[Samsung TV app development](https://developer.samsung.com/smarttv/develop/getting-started/creating-tv-applications.html). No promise of a Samsung-native app until model, playback and installation are verified.
