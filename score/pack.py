"""Build a flash image for the experimental player. Positional scores occupy slots
in order starting at zero. Use '-' for the built-in slot zero and for any
unused external slots. With --onboard the first score goes in slot 16.
Each score has one 4/4 bar per line, e.g. 'E4:4 G4:4 A4:4 R:4'. A tick is a
sixteenth note. Prefix a pitch with '~' to continue it across a bar line.
"""

import argparse
from pathlib import Path

from score_parser import half_reload, read_events


SLOT_COUNT = 64
SLOT_BYTES = 1 << 18
SCORE_DIR = Path(__file__).resolve().parent
DEMO_SCORES = [None, SCORE_DIR / "harbor_lights.txt", SCORE_DIR / "bubble_trail.txt"]
END = b"\x00" * 4


def encode_score(path, bpm):
    if bpm <= 0:
        raise ValueError("BPM must be positive")
    data = bytearray()
    ticks_elapsed = 0
    previous_units = 0
    for bar, pitch, midi, ticks in read_events(path):
        ticks_elapsed += ticks
        # A normal melody unit is 160 one-microsecond ticks. A sixteenth is 15 / BPM seconds.
        # Round each absolute boundary so fractional tick lengths never accumulate drift.
        end_units = (93_750 * ticks_elapsed + bpm // 2) // bpm
        duration_units = end_units - previous_units
        # A single duration unit is reserved for PWM, even for a rest.
        if duration_units == 1:
            raise ValueError(f"bar {bar}: {pitch} rounds to 1 unit reserved for PWM, "
                             "lengthen the event or lower the BPM")
        if not 2 <= duration_units <= 65_534:
            raise ValueError(f"bar {bar}: {pitch} lasts {duration_units} units (expected 2 to 65534)")
        half_period = 0
        letter = 0
        if midi is not None:
            half_period = half_reload(midi) + 1
            if half_period > 8191:
                raise ValueError(f"bar {bar}: {pitch} exceeds the 13-bit half-period range")
            letter = "ABCDEFG".index(pitch[0]) + 1
        word = (letter << 29) | (half_period << 16) | duration_units
        data.extend(word.to_bytes(4, "big"))
        previous_units = end_units
    data.extend(END)
    if len(data) > SLOT_BYTES:
        raise ValueError(f"song exceeds the {SLOT_BYTES // 4 - 1} events available in one slot")
    return data


def build_image(paths, bpm=120):
    """Return packed bytes up to the last score. None denotes an erased slot."""
    if not 1 <= len(paths) <= SLOT_COUNT:
        raise ValueError(f"specify up to {SLOT_COUNT} slots, starting with '-' for built-in Steve")
    if paths[0] is not None and paths[0].resolve() != SCORE_DIR / "lead.txt":
        raise ValueError("slot 0 is on-chip Steve; use '-' before external scores or --slot N SCORE")
    image = bytearray()
    for slot, path in enumerate(paths[1:], start=1):
        if path is None:
            continue
        try:
            data = encode_score(path, bpm)
        except ValueError as exc:
            raise ValueError(f"slot {slot}, {path}: {exc}") from exc
        offset = slot * SLOT_BYTES
        image.extend(b"\xff" * (offset - len(image)))
        image.extend(data)
    if not image:
        raise ValueError("provide at least one external song in slots 1 through 63")
    return bytes(image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", nargs="*", type=Path, metavar="SCORE",
                        help="files in slot order, starting with '-' for built-in Steve")
    parser.add_argument("--bpm", type=int, default=120, help="quarter notes per minute (default 120)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--onboard", action="store_true",
                      help="Arty flash payload at 0x400000, scores start at slot 16")
    mode.add_argument("--slot", type=int, metavar="N",
                        help="produce a compact single-song update for slot N (1–63)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="output binary")
    args = parser.parse_args()
    paths = [None if path == Path("-") else path for path in args.scores]
    try:
        if args.onboard:
            first = 16
            paths = paths or DEMO_SCORES[1:]
            if len(paths) > SLOT_COUNT - first or not any(paths):
                raise ValueError("provide 1 to 48 onboard scores for slots 16 through 63")
            flash_offset = first * SLOT_BYTES
            packed = build_image([None] * first + paths, args.bpm)
            # Include erased slots so rebuilding with fewer songs clears old music.
            image = packed[flash_offset:].ljust(SLOT_COUNT * SLOT_BYTES - flash_offset, b"\xff")
            entries = enumerate(paths, start=first)
        elif args.slot is None:
            paths = paths or DEMO_SCORES
            image = build_image(paths, args.bpm)
            entries = enumerate(paths[1:], start=1)
            flash_offset = 0
        else:
            if not 1 <= args.slot < SLOT_COUNT:
                raise ValueError("single-song updates use external slots 1 through 63")
            if len(paths) != 1 or paths[0] is None:
                raise ValueError("--slot requires exactly one score file")
            image = encode_score(paths[0], args.bpm)
            entries = [(args.slot, paths[0])]
            flash_offset = args.slot * SLOT_BYTES
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(image)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    for slot, path in entries:
        if path is not None:
            print(f"slot {slot:2d}  0x{slot * SLOT_BYTES:06x}  {path.name}")
    print(f"{args.output}: {len(image)} bytes; program at decimal offset {flash_offset}")


if __name__ == "__main__":
    main()
