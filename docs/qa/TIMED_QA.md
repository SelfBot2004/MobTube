# Timed QA and three fallback implementations

Budgets are per check on a running checkout or dedicated emulator, not delivery promises. A timeout is not a pass. A mode proves only what its row lists.

| Mode | Checks | Evidence |
|---|---|---|
| 3 seconds | Parse source XML/Python and verify the phone launcher contract | Host validation |
| 15 seconds | Run link, discovery, and Saved/Recent fixtures with pinned test dependencies already available | Host JVM assertions |
| 30 seconds | Boot the installed app activity and verify it stays in the foreground | Emulator launch only |
| 45 seconds | Rotate portrait → landscape and verify both screenshot dimensions and foreground activity | Emulator geometry; not a full accessibility check |
| 60 seconds | Share a public watch link, confirm player entry and return to the phone screen | Emulator routing; not frame evidence |
| 90 seconds | Cold shared-link launch on the test emulator and a renderer first-frame event from the new process | Live first-frame evidence |
| 2 minutes | Require a real frame and then confirm Back returns to the phone screen | Live rendering and routing; pause/seek still separate |
| 3 minutes | Offline startup, retry, a stale Search callback after changing tabs, Saved navigation, and optionally online recovery | Emulator failure-path coverage |

Run `bash scripts/qa-mode.sh 3s` or `bash scripts/qa-mode.sh 15s`. Host jars are supplied via QA_JSON_JAR, QA_JUNIT_JAR and QA_HAMCREST_JAR. For emulator modes, point ANDROID_SERIAL at a dedicated test emulator, never a user's device. Use separate three-minute slots after a candidate fix finishes building, one failure family at a time. Save SHA, command, expected/actual and only the relevant evidence; if red, reproduce once and hand off or roll back. No uncontrolled retries or automatic releases.

## Three independent fallback implementations

1. **Discovery:** ordered, bounded deduplication plus request-local query guards; retain Home results if a later batch fails. Host fixture covers ordering, duplicates, capacity and independent requests. Emulator acceptance: Home shows more than the last batch, rapid Search changes never replace a newer result with an older query, and late failures don't erase usable cards.
2. **Saved/Recent:** per-list capped, deduplicated records with corruption recovery, repeat-open metadata preservation, and no persisted arbitrary thumbnail URL. Host fixture covers 16 checks. Emulator acceptance: restart retains the correct lists, invalid preferences do not crash, and a repeat shared link doesn't erase an existing title.
3. **Share/paste handling:** only recognised YouTube hosts and exact video IDs; malformed and unrelated shared URLs are rejected without disrupting Browse. Host fixture covers common supported links and malformed/foreign hosts. Emulator acceptance: Android Share opens the correct clip, and an unrelated URL stays on a safe in-app path.

**Pre-AFK validation:** 3-second run passed locally; five JUnit tests and 16 Saved/Recent fixture checks passed together. Target-device tests remain pending. Do not advance a fallback to the release branch until its matching emulator checks pass.

**Minute checkpoints:** one line per active contributor, e.g. `progress | evidence | next action`. If blocked, mark the reason and use the handoff rules in [AFK execution](AFK_EXECUTION.md). Minute checkpoints are for active work only; there is no one-minute delivery or reminder loop.
