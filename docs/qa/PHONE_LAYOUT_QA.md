# MobTube phone layout workstream

Target: Galaxy A15 5G, approximately 360 × 780 dp at the configured 1080 × 2340 / 480 dpi emulator surrogate. Samsung three-button navigation is primary, gesture navigation secondary. Build SDK and release status are separate from hardware verification.

## Audit and scoped patch

- Keep target-34 default decor fitting and `adjustResize`; don't add blind notch/nav padding on top of framework insets.
- Preserve a typed-but-unsubmitted search draft and caret across rotation; keep submitted query and results state separate.
- Choose the wider layout only when the window reports at least 600 dp of width, not simply because the device is sideways. Use a scrollable vertical side rail so Home/Saved/Recent remain reachable in short windows when the keyboard is visible.
- Keep only one launcher and make sure the portrait tab row, search and the inherited player controls remain independent of system buttons. The launcher layout patch does not yet change the SmartTube player.
- A screenshot showing an enabled cutout overlay is not proof of safe bounds. Test against the insets reported for the activity, and record exact bounds for the three nav targets and search. For inherited player controls, repeat with the controls explicitly revealed and the player paused.
- At compile SDK < 35 preserve existing decor ownership; if the app later targets API 35 or higher, rerun the system-bar/cutout contracts and deliberately add edge-to-edge insets rather than assuming this baseline still holds.

## Primary run

| UK time | Work | Proof before moving on |
| --- | --- | --- |
| 15:10–15:55 | Verify baseline emulator UI; land scoped layout patch separately | App launch; 1080 × 2340 at 480 dpi; three-button and tall cutout confirmed active; two orientations |
| 15:55–16:50 | Test with keyboard and rotate with a draft | Type a nonempty search without submitting; rotate both ways; assert same field contents, no unsolicited search. Open and dismiss IME, ensuring keyboard cannot cover the Go button and can be dismissed with Back. |
| 16:50–17:45 | Touch targets and system UI clearance | Use window insets plus accessibility rectangle, not raw resolution. Confirm center of Go and each tab both receives clicks and lies inside the app's safe visible region; 48 dp targets where practical. Pause playback, reveal its controls and check seek/play/Back without interacting with system buttons. Test Samsung three-button surrogate first. |
| 17:45–18:40 | Accessibility and small-window pass | Increase emulator font scale (1.3 then 2.0), shrink window and test side rail/tab reachability, long labels, screen reader order, text contrast, gesture mode as secondary, and narrow-window fallback. Restore emulator settings afterward. |
| 18:40–19:10 | Re-run failure cases on the candidate SHA | Repeat exact failed step and initial navigation/rotation smoke on the same APK and SHA. |
| 19:10–19:30 | Freeze last clean candidate and document evidence | Mark what was checked on emulator, what still requires physical Samsung hardware, and any known blocked player-flow checks. Do not release a failing build. |

## Fallbacks

- **APK not compiling:** verify patch applicability separately; static review manifest/theme, widths, minimum touch targets and content labels. Do not mark runtime tests passed. Hand current build error to release workstream.
- **Emulator won't boot or cutout overlay not available:** check launch layout on any existing compatible phone emulator, mark exact cutout/nav assertions unverified, and add these cases to device checklist.
- **Live networking fails:** run draft rotation, Saved/Recent empty state and navigation tests offline; do not claim player chrome beyond a local known-good stream.
- **Keyboard or rotation regresses late:** revert the isolated layout patch rather than shipping a regression. Keep the 3-button/cutout evidence separate for the reverted candidate.
