"""Rebuild the embedded Verilog note table from lead.txt, or check it with --check."""

import argparse
from pathlib import Path
import re


SCORE = Path(__file__).with_name("lead.txt")
RTL = SCORE.parent.parent / "src" / "melody_score.v"
BEGIN = "    // BEGIN generated score\n"
END = "    // END generated score\n"
SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
# Active-high gfedcba. The display uses lowercase b and d.
SEGMENTS = {"C": 0x39, "D": 0x5E, "E": 0x79, "F": 0x71, "G": 0x3D, "A": 0x77, "B": 0x7C}


def midi_note(pitch):
    letter, accidental, octave = re.fullmatch(r"([A-G])([#b]?)([0-9])", pitch).groups()
    return (int(octave) + 1) * 12 + SEMITONES[letter] + {"#": 1, "b": -1, "": 0}[accidental]


def half_reload(midi):
    hz = 440.0 * 2 ** ((midi - 69) / 12)
    reload_value = round(1_000_000 / (2 * hz)) - 1
    if not 1 <= reload_value <= 8191:
        raise ValueError(f"Transposed MIDI note {midi} falls outside the player's 13-bit pitch range")
    return reload_value


def read_events(path, max_tied_ticks=None):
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
                if max_tied_ticks is not None and previous_ticks + ticks > max_tied_ticks:
                    raise ValueError(f"Bar {bar}: tied {start_pitch} exceeds {max_tied_ticks} ticks")
                events[-1] = (start_bar, start_pitch, midi, previous_ticks + ticks)
                continue
            events.append((bar, pitch, midi, ticks))
        if total != 16:
            raise ValueError(f"Bar {bar} has {total} ticks; expected 16 in 4/4")
    if not events:
        raise ValueError("Empty score")
    return events


def generate():
    events = read_events(SCORE, max_tied_ticks=16)
    pitches = set()
    for _, _, midi, _ in events:
        if midi is not None:
            pitches.update(range(midi - 12, midi + 13))
    lowest = min(pitches, default=0)
    # The twelve-note margin below every written note also leaves base code 0 free for rests.
    pitch_bits = max(5, (max(pitches, default=0) - lowest).bit_length())
    rows = []
    previous_bar = 0
    for index, (bar, pitch, midi, ticks) in enumerate(events):
        if bar != previous_bar:
            rows.append(f"            // Bar {bar}")
            previous_bar = bar
        code = 0 if midi is None else midi - lowest
        rows.append(f"            {index:2d}: event_data = {{{pitch_bits}'d{code}, 4'd{ticks - 1}}};  // {pitch}, {ticks} ticks")
    tones = []
    for midi in sorted(pitches):
        name = NOTE_NAMES[midi % 12]
        tones.append(f"            {midi - lowest:2d}: tone_data = {{13'd{half_reload(midi)}, "
                     f"7'h{SEGMENTS[name[0]]:02x}}};  // {name}{midi // 12 - 1}")
    return "\n".join([
        f"    localparam EVENT_COUNT = {len(events)};",
        "    localparam INDEX_WIDTH = EVENT_COUNT > 1 ? $clog2(EVENT_COUNT) : 1;",
        f"    localparam PITCH_BITS = {pitch_bits};",
        "    function [PITCH_BITS+3:0] event_data;",
        "        input [INDEX_WIDTH-1:0] address;",
        "        case (address)",
        *rows,
        "            default: event_data = 0;  // one-tick rest",
        "        endcase",
        "    endfunction",
        "",
        "    function [19:0] tone_data;",
        "        input [PITCH_BITS-1:0] pitch;",
        "        case (pitch)",
        *tones,
        "            default: tone_data = 0;",
        "        endcase",
        "    endfunction",
        "",
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = RTL.read_text(encoding="utf-8")
    before, generated = text.split(BEGIN)
    _, after = generated.split(END)
    updated = before + BEGIN + generate() + END + after
    if args.check:
        if updated != text:
            raise SystemExit("Score table is stale. Run python score/generate.py")
    else:
        RTL.write_text(updated, encoding="utf-8", newline="\n")
