# MobTube build and QA status

**Progress checkpoint:** 18:00 UK. **Development cutoff:** 21:30 UK on 12 December 2026. First deliverable is a verified phone APK. After the phone gate, MobTube TV gets the same UI at TV scale with D-pad navigation. It does not replace the existing VeyTube TV build.

| Gate | State |
| --- | --- |
| Product review and prioritized development plan | Written |
| Phone home, search, saved items, recent history, shared video links | Source implemented, pending runtime evidence |
| Existing SmartTube playback engine wired into the mobile entry point | Source implemented, real playback not yet verified |
| ARM64 APK builds with distinct identity and valid signature | Passed on candidate `5514c28` (build, package and signature) |
| Android 34 emulator with phone-shaped screen, cutout and three buttons | Passed on f4a2fe0 in run 48989712024: install, portrait/landscape/return, Saved, share link opens player, and Back |
| Candidate phone UI, cutout, and three-button navigation | Passed on `5514c28`: portrait and landscape, controls clear of system bars, five controls at least 48 dp. |
| Public video first frame | Failed on candidate `5514c28`: player opened; no frame within 60 seconds. Home and Trending did not load. Cause not established. |
| Search results and playback advance/pause/seek/return | Not verified on live content. APK upload was skipped. |
| Real Galaxy A15 5G and Samsung system UI | Not verified remotely |
| MobTube Android TV build, same UI and remote input | Design specified; not built or verified |

[Adaptive client and Android TV acceptance](docs/ADAPTIVE_CLIENT.md)

Do not call player entry a successful playback. Keep the first stable APK separately from experimental feature batches. Add a batch only after the previous one passes; if a regression cannot be resolved promptly, revert the offending batch.

[AFK execution plan and QA gates](docs/qa/AFK_EXECUTION.md) · [Baseline build and emulator run](https://github.com/SelfBot2004/MobTube/actions/runs/48989712024)

**16:00 UK:** queued candidate `02b805b` with redacted transport, format and decoder diagnostics. The first-frame requirement is unchanged. [Candidate evidence run](https://github.com/SelfBot2004/MobTube/actions/runs/48991983216).

**16:30 UK:** candidate `0ef0f53` built again, but live video did not render. Test gate withheld the APK. [Latest emulator run](https://github.com/SelfBot2004/MobTube/actions/runs/48997008481).

**Next candidate:** [run 48998345540](https://github.com/SelfBot2004/MobTube/actions/runs/48998345540) checks offline recovery, live search, result-to-player routing, Back and live first frame independently. Fixed-label diagnostics now distinguish player binding from format retrieval without logging URLs or credentials.
