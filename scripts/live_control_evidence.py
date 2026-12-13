"""Read-only validation for MobTube phone CI; this module never writes a release receipt.

Caller must first verify the exact candidate installation, stable process, actual
first frame, UI actions, seek target independently (e.g. timeline UI position),
and Back. Samples and cutoffs must share one Android monotonic clock domain.
"""
from dataclasses import dataclass
import re

RECORD = re.compile(
    r"CONTROL_SAMPLE session=([1-9][0-9]{0,18}) seq=(0|[1-9][0-9]{0,2}) "
    r"t=(0|[1-9][0-9]{0,14}) pos=(0|[1-9][0-9]{0,14}) ready=([01]) playing=([01])"
)


class EvidenceError(ValueError):
    """Evidence is missing or ambiguous; cannot establish a pass."""


@dataclass(frozen=True)
class Sample:
    session: int
    seq: int
    t_ms: int
    pos_ms: int
    ready: int
    playing: int


@dataclass(frozen=True)
class Window:
    """Inclusive minimum sequence/time and exclusive maximum sequence/device time."""

    min_seq: int
    max_seq: int
    min_t_ms: int
    max_t_ms: int


def parse_samples(lines):
    """Read raw, PID-filtered logcat once after the run; do not concatenate dumps."""
    samples = []
    for line in lines:
        if not line.startswith("CONTROL_SAMPLE"):
            continue
        match = RECORD.fullmatch(line.rstrip("\n"))
        if match is None:
            raise EvidenceError("Malformed control sample")
        samples.append(Sample(*map(int, match.groups())))
        if len(samples) > 160:
            raise EvidenceError("Too many control samples")
    return tuple(samples)


def _window(rows, w):
    if not (0 <= w.min_seq < w.max_seq <= 160 and 0 <= w.min_t_ms < w.max_t_ms):
        raise EvidenceError("Invalid sample window")
    sliced = [s for s in rows if w.min_seq <= s.seq < w.max_seq
              and w.min_t_ms <= s.t_ms < w.max_t_ms]
    if len(sliced) < 3 or sliced[-1].t_ms - sliced[0].t_ms < 450:
        raise EvidenceError("Insufficient samples in action window")
    return sliced


def _advance(rows):
    if not all(s.ready == s.playing == 1 for s in rows):
        raise EvidenceError("Playing controls window did not stay in playing state")
    deltas = [new.pos_ms - old.pos_ms for old, new in zip(rows, rows[1:])]
    if any(not 0 <= dp <= 3 * (new.t_ms - old.t_ms) + 150
           for dp, old, new in zip(deltas, rows, rows[1:])):
        raise EvidenceError("Playback movement is inconsistent with elapsed time")
    if sum(deltas) < 400:
        raise EvidenceError("Playback position did not advance")


def _paused(rows):
    if not all(s.ready == s.playing == 0 for s in rows):
        raise EvidenceError("Paused controls window did not stay paused")
    if max(s.pos_ms for s in rows) - min(s.pos_ms for s in rows) > 160:
        raise EvidenceError("Position moved while paused")


def verify_controls(rows, initial, paused, sought, resumed, *, expected_seek_ms):
    """Raise on any ambiguous window; a return alone is not a release pass."""
    if not (type(expected_seek_ms) is int and expected_seek_ms >= 0):
        raise EvidenceError("Seek target must be independently supplied")
    rows = tuple(rows)
    if not rows or len(rows) > 160 or rows[0].seq != 0 or rows[0].session <= 0:
        raise EvidenceError("Missing first-frame sample or invalid session")
    session = rows[0].session
    if any(s.session != session or not 0 <= s.seq < 160 or s.pos_ms < 0 or s.t_ms < 0
           or not (s.playing in (0, 1) and s.ready in (0, 1)) or s.playing > s.ready for s in rows):
        raise EvidenceError("Mixed session or invalid control state")
    if any(new.seq != old.seq + 1 or not 125 <= new.t_ms - old.t_ms <= 1250
           for old, new in zip(rows, rows[1:])):
        raise EvidenceError("Duplicate, missing, or implausibly timed control sample")
    windows = (initial, paused, sought, resumed)
    if any(old.max_seq > new.min_seq or old.max_t_ms > new.min_t_ms
           for old, new in zip(windows, windows[1:])):
        raise EvidenceError("Action windows overlap or are unordered")
    i, p, s, r = (_window(rows, w) for w in windows)
    _advance(i)
    _paused(p)
    _paused(s)
    # Check that the values on either side of the seek agree with the same
    # position before/after advance/pause transitions. A spontaneous jump during
    # the pause or resume transition must not masquerade as a touch seek.
    if not 0 <= p[0].pos_ms - i[-1].pos_ms <= 3 * (p[0].t_ms - i[-1].t_ms) + 160:
        raise EvidenceError("Pause transition disagrees with playback position")
    if abs(expected_seek_ms - p[-1].pos_ms) < 5000:
        raise EvidenceError("Expected seek is too close to prior paused position")
    if any(abs(x.pos_ms - expected_seek_ms) > 1000
           or abs(x.pos_ms - p[-1].pos_ms) < 4000 for x in s):
        raise EvidenceError("Seek did not take paused playback to the expected position")
    if not -160 <= r[0].pos_ms - s[-1].pos_ms <= 3 * (r[0].t_ms - s[-1].t_ms) + 160:
        raise EvidenceError("Resume was not continuous from the sought position")
    _advance(r)
