"""Host-only synthetic proof logic tests, not emulator evidence."""
from dataclasses import replace
import unittest

from live_control_evidence import (
    EvidenceError, Window, parse_samples, verify_controls,
)


def logs():
    out = ["STAGE PLAYER_BOUND", "FIRST_FRAME"]
    for seq in range(16):
        if seq < 4:
            pos, ready = 3000 + 250 * seq, 1
        elif seq < 8:
            pos, ready = 3900, 0
        elif seq < 12:
            pos, ready = 20000, 0
        else:
            pos, ready = 20000 + 250 * (seq - 12), 1
        out.append(f"CONTROL_SAMPLE session=82555555 seq={seq} t={10000 + seq * 250} "
                   f"pos={pos} ready={ready} playing={ready}")
    return out


WINDOWS = tuple(Window(lo, lo + 4, 10000 + 250 * lo, 10000 + 250 * (lo + 4))
                for lo in range(0, 16, 4))


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.rows = parse_samples(logs())

    def proof(self, rows=None, *, windows=WINDOWS, target=20000):
        verify_controls(self.rows if rows is None else rows, *windows, expected_seek_ms=target)

    def change(self, i, **kw):
        return self.rows[:i] + (replace(self.rows[i], **kw),) + self.rows[i+1:]

    def test_exact_protocol(self):
        self.proof()
        self.assertEqual(len(self.rows), 16)

    def test_no_first_sample(self):
        with self.assertRaisesRegex(EvidenceError, "first-frame"):
            self.proof(self.rows[1:])

    def test_malformed_lines(self):
        for line in ("CONTROL_SAMPLE missing",
                     logs()[-1] + " garbage",
                     logs()[-1].replace("pos=20750", "pos=-1"),
                     logs()[-1].replace("ready=1", "ready=4")):
            with self.subTest(line=line), self.assertRaises(EvidenceError):
                parse_samples([line])

    def test_mixed_session(self):
        with self.assertRaisesRegex(EvidenceError, "Mixed session"):
            self.proof(self.change(8, session=100))

    def test_duplicate_missing_reverse_order(self):
        for rows in (self.rows[:3] + (self.rows[2],) + self.rows[3:],
                     self.rows[:3] + self.rows[4:],
                     self.rows[:3] + (self.rows[4], self.rows[3]) + self.rows[5:]):
            with self.subTest(len=len(rows)), self.assertRaisesRegex(EvidenceError, "Duplicate"):
                self.proof(rows)

    def test_unphysical_clock(self):
        for t_ms in (9999, 10251, 20000):
            with self.subTest(t=t_ms), self.assertRaisesRegex(EvidenceError, "implausibly timed"):
                self.proof(self.change(2, t_ms=t_ms))

    def test_playback_jump_or_stall(self):
        with self.assertRaisesRegex(EvidenceError, "inconsistent"):
            self.proof(self.change(1, pos_ms=6000))
        stalled = tuple(replace(s, pos_ms=3000) if s.seq < 4 else s for s in self.rows)
        with self.assertRaisesRegex(EvidenceError, "did not advance"):
            self.proof(stalled)

    def test_pause_slide_or_still_playing(self):
        with self.assertRaisesRegex(EvidenceError, "moved while paused"):
            self.proof(self.change(5, pos_ms=4300))
        with self.assertRaisesRegex(EvidenceError, "did not stay paused"):
            self.proof(self.change(5, ready=1, playing=1))

    def test_pause_jump_before_observation(self):
        jumped = tuple(replace(s, pos_ms=10000) if 4 <= s.seq < 8 else s for s in self.rows)
        with self.assertRaisesRegex(EvidenceError, "Pause transition"):
            self.proof(jumped)

    def test_seek_wrong_or_trivial_destination(self):
        with self.assertRaisesRegex(EvidenceError, "expected position"):
            self.proof(target=40000)
        with self.assertRaisesRegex(EvidenceError, "too close"):
            self.proof(target=3950)

    def test_seek_in_reverse_supported(self):
        shifted = tuple(replace(s, pos_ms=s.pos_ms+27000) if s.seq < 8 else s for s in self.rows)
        self.proof(shifted)

    def test_resume_must_stay_near_sought_position(self):
        shifted = tuple(replace(s, pos_ms=s.pos_ms+4000) if s.seq >= 12 else s for s in self.rows)
        with self.assertRaisesRegex(EvidenceError, "Resume was not continuous"):
            self.proof(shifted)

    def test_overlapping_or_late_window(self):
        with self.assertRaisesRegex(EvidenceError, "overlap"):
            self.proof(windows=(WINDOWS[0], WINDOWS[0], *WINDOWS[2:]))
        with self.assertRaisesRegex(EvidenceError, "Insufficient"):
            self.proof(windows=(*WINDOWS[:3], Window(12, 16, 13749, 14000)))


if __name__ == "__main__":
    unittest.main()
