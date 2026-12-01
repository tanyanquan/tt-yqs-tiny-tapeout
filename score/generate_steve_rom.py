"""Generate the hardwired slot-zero score at the same pitch and tempo as the flash player."""

import argparse
from pathlib import Path

from generate import SCORE, read_events
from pack import encode_score


OUTPUT = Path(__file__).resolve().parents[1] / "src" / "steve_rom.v"


def generate_rom():
    events = read_events(SCORE)
    if len(events) > 63:
        raise ValueError("The six-bit Steve ROM index has room for 63 events and the terminator")
    encoded = encode_score(SCORE, 120)
    rows = []
    for index, (bar, pitch, _, _) in enumerate(events):
        word = int.from_bytes(encoded[index * 4:index * 4 + 4], "big")
        rows.append(f"            6'd{index}: record = 32'h{word:08x};"
                    f"  // Bar {bar}: {pitch}, {word & 0xffff} ms")
    return "\n".join([
        "// SPDX-License-Identifier: Apache-2.0",
        "// Generated from score/lead.txt by score/generate_steve_rom.py.",
        "`default_nettype none",
        "module steve_rom (",
        "    input wire [5:0] index,",
        "    output reg [31:0] record",
        ");",
        "    always @* begin",
        "        case (index)",
        *rows,
        "            default: record = 32'd0;  // End of song",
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
