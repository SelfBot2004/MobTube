# MobTube AFK workstream: Saved, Recent and privacy

Scope: the phone flavor's local Saved/Recent data. No account sync, TV edits, or release claim. Baseline audit inspected MobileActivity and the mobile manifest. Proposed changes below are not landed or device-verified.

## Review and smallest safe changes

| Priority | Finding | Minimal implementation | Acceptance |
| --- | --- | --- | --- |
| P0 | Android SharedPreferences getString can throw ClassCastException if the stored key exists with a different type. local() currently catches only malformed JSON. | Catch ClassCastException alongside JSONException on read and isolate the fallen-back list by key. Leave the other key intact. | Seed integer recent and valid saved; Recent opens empty, Saved still displays the record; no fatal crash. Repeat inversely. |
| P0 | local() accepts duplicate IDs and unbounded valid rows; writes cap both lists to 80. | Bound input length (e.g. 256 KiB after field length limits are enforced on new writes), admit only valid WatchLink IDs, keep first occurrence and stop at 80 unique valid records on read. Avoid changing the format before baseline passes. | Seed bad JSON, mixed null/object/scalar rows, duplicate IDs and 85 valid IDs. Bad JSON opens empty; mixed data shows only the first 80 valid unique IDs in order. |
| P1 | Tapping the same video via a URL entry can replace its existing title/subtitle with blanks. | Before moving an ID to the top of Recent, fill empty incoming fields from the existing local record (but not by mutating the object passed to PlaybackPresenter). Do not alter the Saved record. | Open known titled result, then share same video; one Recent entry, original nonempty title retained. Reopen after process restart. |
| P1 | Full remote thumbnail strings are persisted and later loaded; query strings may contain tokens. | Either do not store thumbnails in local lists, or derive an HTTPS thumbnail only from the validated ID and fixed host. Ignore persisted old image values on read; next explicit write removes the legacy field. Use a placeholder if offline. | Interpret a legacy adversarial image value as ignored, retain local title and open video correctly; confirm new stored JSON contains no URL/query string. |
| P1 | No in-app way to clear Recently opened while keeping Saved. | Add a visible Clear recent action in Recent, default-cancel confirmation, and remove only the recent key. Keep wording “Recently opened” since tapping/opening is not validated playback and a failed launch can still appear. | Cancel leaves both lists; confirm clears only Recent; still clear after forced restart. If future opt-out is added, ensure it gates writes independently of clear. |
| P2 | Save action is discoverable only via long press; 80 Saved cap drops oldest quietly. | Add an explicit accessible More/Save affordance once the baseline is stable; do not grow Saved limit until the model is paginated and tested on low RAM. Document the cap or offer safe export. | TalkBack reads an identifiable “Save [title]” action; rotation preserves selected tab; 81st save follows chosen visible cap policy. |

The manifest opts out of Android app backup, but this is not encryption or a guarantee about every vendor's device-transfer behavior. The local file contains viewing metadata and should not be logged, uploaded, or treated as a secure vault. First-run QA must use a clean debug emulator, not a user's installation.

## Primary and fallback schedule, UK time

| Window | Primary if APK and browse flow permit | Fallback when runtime/service is blocked |
| --- | --- | --- |
| Now–15:30 | Review failure handling, check Save/Recent on a clean debug emulator, prepare independent patch. | Stage corrupt/type/cap fixtures and verify WatchLink ID filtering without network. Do not claim runtime passes. |
| 15:30–16:30 | Land per-key typed-read and unique/bounded normalization after integration clears. Test malformed/type/null/duplicate cases. | Add codec-focused tests from fixture cases, or reproduce offline if no live feed. Do not touch recommendation/player code. |
| 16:30–17:30 | Exercise save/remove/force-stop/rotate and same-video reopen metadata retention. Review any legacy fields. | Add import fixtures and document exact adb procedure; isolate from unrelated emulator failures. |
| 17:30–18:20 | If baseline survives, land independent Clear Recent and test cancel/confirm persistence and Saved isolation. | Keep action patch separate pending runtime approval; inspect UI visibility and accessibility offline. |
| 18:20–19:10 | Test both orientations with cutout and 3-button mode; check negative and mixed fixture runs, enforce rollback on regression. | Capture last known compile/test evidence; report which checkpoints cannot run. |
| 19:10–19:30 | Record commit, pass counts and open limitations in QA status. No late speculative code. | Report exact blocker and last stable commit; do not label unverified package a release. |

## Reproducible smoke outline

On a disposable debug emulator with MobTube installed, force-stop the app. Use `adb shell run-as com.selfbot2004.mobtube` to seed the test app's `shared_prefs/mobtube_library_v1.xml` (generated by creating a normal record first); write integer type fixtures or XML-escaped JSON string fixtures. Never run this on a personal handset. Reopen MobileActivity, tap Saved or Recent using accessibility bounds, assert expected titles/counts, and inspect crash logs. Repeat cold launch and rotation. For non-fixture tests, persist and remove a real result through taps and inspect the user-facing list; a seed passing does not prove suggestions, player rendering or real hardware.
