"""Read the shared score format for the built-in ROM and flash library."""

from pathlib import Path
import re


SCORE = Path(__file__).with_name("lead.txt")
SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_note(pitch):
    letter, accidental, octave = re.fullmatch(r"([A-G])([#b]?)([0-9])", pitch).groups()
    return (int(octave) + 1) * 12 + SEMITONES[letter] + {"#": 1, "b": -1, "": 0}[accidental]


def half_period_us(midi):
    """Return the 13-bit half-period stored directly in a score record."""
    hz = 440.0 * 2 ** ((midi - 69) / 12)
    period = round(500_000 / hz)
    if not 1 <= period <= 8191:
        raise ValueError(f"MIDI note {midi} falls outside the player's 13-bit pitch range")
    return period


def read_events(path):
    events = []
    for bar, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        total = 0
        for token in line.split():
            event = re.fullmatch(r"(~?)(R|[A-G][#b]?[0-9]):([0-9]+)", token)
            if not event or not 1 <= int(event[3]) <= 16:
                raise ValueError(f"Bar {bar}: expected pitch and 1 to 16 ticks, got {token!r}")
            tie, pitch, tick_text = event.groups()
            ticks = int(tick_text)
            total += ticks  # Count the written duration in this bar, including continuations.
            midi = None if pitch == "R" else midi_note(pitch)
            if tie:
                if midi is None or not events or events[-1][2] != midi:
                    raise ValueError(f"Bar {bar}: {token!r} must continue the preceding sounding pitch")
                start_bar, start_pitch, _, previous_ticks = events[-1]
                events[-1] = (start_bar, start_pitch, midi, previous_ticks + ticks)
                continue
            events.append((bar, pitch, midi, ticks))
        if total != 16:
            raise ValueError(f"Bar {bar} has {total} ticks; expected 16 in 4/4")
    if not events:
        raise ValueError("Empty score")
    return events
