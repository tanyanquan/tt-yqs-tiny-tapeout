"""Generate the hardwired slot-zero score at the same pitch and tempo as the flash player."""

import argparse
from pathlib import Path

from score_parser import SCORE, read_events
from pack import encode_score


OUTPUT = Path(__file__).resolve().parents[1] / "src" / "steve_rom.v"


BPM = 120
CLOSING_US = 5_181_000  # Player duration 21.181 s minus 16 s of music.


def generate_rom():
    events = read_events(SCORE)
    labels = [f"Bar {bar}: {pitch}" for bar, pitch, _, _ in events]
    labels.append("Closing rest")
    if len(labels) > 63:
        raise ValueError("The six-bit Steve ROM index has room for 63 events and the terminator")
    encoded = encode_score(SCORE, BPM)
    words = [int.from_bytes(encoded[i:i+4], "big") for i in range(0, len(encoded), 4)]
    # A zero pitch with a nonzero duration is a rest, followed by the usual stop.
    rest_units = (CLOSING_US + 80) // 160
    if not 2 <= rest_units <= 65534:
        raise ValueError("Closing rest must fit one melody record")
    words.insert(-1, rest_units)
    # Zero denotes both the silent pitch and the terminating duration.
    tones = sorted({word >> 16 for word in words})
    durations = sorted({word & 0xffff for word in words})
    tone_bits = max(1, (len(tones) - 1).bit_length())
    duration_bits = max(1, (len(durations) - 1).bit_length())
    event_rows = []
    for index, (label, word) in enumerate(zip(labels, words[:-1], strict=True)):
        tone, duration = word >> 16, word & 0xffff
        event_rows.append(
            f"            6'd{index}: {{tone_id, duration_id}} = "
            f"{{{tone_bits}'d{tones.index(tone)}, {duration_bits}'d{durations.index(duration)}}};"
            f"  // {label}, {duration} units")
    tone_rows = [
        f"            {tone_bits}'d{i}: record[31:16] = {{3'd{tone >> 13}, 13'd{tone & 0x1fff}}};"
        for i, tone in enumerate(tones) if tone
    ]
    duration_rows = [
        f"            {duration_bits}'d{i}: record[15:0] = 16'd{duration};"
        for i, duration in enumerate(durations) if duration
    ]
    return "\n".join([
        "// SPDX-License-Identifier: Apache-2.0",
        "// Generated from score/lead.txt by score/generate_steve_rom.py.",
        "`default_nettype none",
        "module steve_rom (",
        "    input wire [5:0] index,",
        "    output reg [31:0] record",
        ");",
        "    // Repeated tones and durations share entries in two small tables.",
        f"    reg [{tone_bits - 1}:0] tone_id;",
        f"    reg [{duration_bits - 1}:0] duration_id;",
        "    always @* begin",
        "        case (index)",
        *event_rows,
        "            default: {tone_id, duration_id} = 0;  // End of song",
        "        endcase",
        "    end",
        "",
        "    always @* begin",
        "        // Each tone specifies a display letter and a half-period in 1 us melody ticks (16 project clocks each).",
        "        case (tone_id)",
        *tone_rows,
        "            default: record[31:16] = 16'd0;",
        "        endcase",
        "        case (duration_id)",
        *duration_rows,
        "            default: record[15:0] = 16'd0;",
        "        endcase",
        "    end",
        "endmodule",
        "`default_nettype wire",
        "",
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rtl = generate_rom()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text() != rtl:
            parser.exit(1, "Steve ROM is stale. Run python3 score/generate_steve_rom.py\n")
    else:
        OUTPUT.write_text(rtl, encoding="utf-8", newline="\n")
