"""Rebuild the embedded Verilog note table from lead.txt, or check it with --check."""

import argparse
from pathlib import Path
import re


SCORE = Path(__file__).with_name("lead.txt")
RTL = SCORE.parent.parent / "src" / "melody_score.v"
BEGIN = "    // BEGIN generated score\n"
END = "    // END generated score\n"
SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def half_reload(pitch):
    if pitch == "R":
        return 0
    letter, accidental, octave = re.fullmatch(r"([A-G])([#b]?)([0-9])", pitch).groups()
    midi = (int(octave) + 1) * 12 + SEMITONES[letter] + {"#": 1, "b": -1, "": 0}[accidental]
    hz = 440.0 * 2 ** ((midi - 69) / 12)
    reload_value = round(1_000_000 / (2 * hz)) - 1
    if not 1 <= reload_value <= 4095:
        raise ValueError(f"{pitch} falls outside the player's 12-bit pitch range")
    return reload_value


def generate():
    rows = []
    size = 0
    for bar, line in enumerate(SCORE.read_text(encoding="utf-8").splitlines(), start=1):
        total = 0
        rows.append(f"            // Bar {bar}")
        for token in line.split():
            event = re.fullmatch(r"(R|[A-G][#b]?[0-9]):([0-9]+)", token)
            if not event or not 1 <= int(event[2]) <= 15:
                raise ValueError(f"Bar {bar}: expected pitch and 1 to 15 ticks, got {token!r}")
            pitch, ticks = event[1], int(event[2])
            rows.append(f"            {size:2d}: lookup = {{12'd{half_reload(pitch)}, 4'd{ticks}}};  // {pitch}")
            total += ticks
            size += 1
        if total != 16:
            raise ValueError(f"Bar {bar} has {total} ticks; expected 16 in 4/4")
    if not size:
        raise ValueError("Empty score")
    return "\n".join([
        f"    localparam EVENT_COUNT = {size};",
        "    localparam INDEX_WIDTH = EVENT_COUNT > 1 ? $clog2(EVENT_COUNT) : 1;",
        "    function [15:0] lookup;",
        "        input [INDEX_WIDTH-1:0] address;",
        "        case (address)",
        *rows,
        "            default: lookup = {12'd0, 4'd1};",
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
