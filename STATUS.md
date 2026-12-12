# MobTube build and QA status

**Cutoff:** 19:30 UK time on 12 December 2026. First deliverable is a verified phone APK. After the phone gate, MobTube TV gets the same UI at TV scale with D-pad navigation. It does not replace the existing VeyTube TV build.

| Gate | State |
| --- | --- |
| Product review and prioritized development plan | Written |
| Phone home, search, saved items, recent history, shared video links | Source implemented, pending runtime evidence |
| Existing SmartTube playback engine wired into the mobile entry point | Source implemented, real playback not yet verified |
| ARM64 APK builds with distinct identity and valid signature | Passed on 042643e (build and package verification) |
| Android 34 emulator with phone-shaped screen, cutout and three buttons | Installs and launches; first portrait and landscape checks passed. Switching back to portrait flaked in run 48988974762; rotation wait fixed in f4a2fe0, retest pending |
| Live search and real video first frame, pause/seek/return | Pending |
| Real Galaxy A15 5G and Samsung system UI | Not verified remotely |
| MobTube Android TV build, same UI and remote input | Design specified; not built or verified |

[Adaptive client and Android TV acceptance](docs/ADAPTIVE_CLIENT.md)

Do not call player entry a successful playback. Keep the first stable APK separately from experimental feature batches. Add a batch only after the previous one passes; if a regression cannot be resolved promptly, revert the offending batch.

[AFK execution plan and QA gates](docs/qa/AFK_EXECUTION.md) · [Baseline build and emulator run](https://github.com/SelfBot2004/MobTube/actions/runs/48988078295)
