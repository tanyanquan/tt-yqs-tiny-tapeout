"""Build a flash image for the experimental player. Positional scores occupy slots
in order starting at zero. Use '-' in place of a score to leave that slot empty.
Each score has one 4/4 bar per line, e.g. 'E4:4 G4:4 A4:4 R:4'. A tick is a
sixteenth note. Prefix a pitch with '~' to continue it across a bar line.
"""

import argparse
from pathlib import Path

from generate import NOTE_NAMES, half_reload, read_events


SLOT_COUNT = 64
SLOT_BYTES = 1 << 18
SCORE_DIR = Path(__file__).resolve().parent
DEMO_SCORES = [SCORE_DIR / name for name in ("lead.txt", "harbor_lights.txt", "bubble_trail.txt")]
END = b"\x00" * 4


def encode_score(path, bpm):
    if bpm <= 0:
        raise ValueError("BPM must be positive")
    data = bytearray()
    ticks_elapsed = 0
    previous_ms = 0
    for bar, pitch, midi, ticks in read_events(path):
        ticks_elapsed += ticks
        # Round each absolute boundary so fractional tick lengths never accumulate drift.
        end_ms = (15_000 * ticks_elapsed + bpm // 2) // bpm
        duration_ms = end_ms - previous_ms
        if not 1 <= duration_ms <= 65_534:
            raise ValueError(f"bar {bar}: {pitch} lasts {duration_ms} ms (expected 1 to 65534)")
        half_period = 0
        letter = 0
        if midi is not None:
            half_period = half_reload(midi) + 1
            if half_period > 8191:
                raise ValueError(f"bar {bar}: {pitch} exceeds the 13-bit half-period range")
            letter = "ABCDEFG".index(NOTE_NAMES[midi % 12][0]) + 1
        word = (letter << 29) | (half_period << 16) | duration_ms
        data.extend(word.to_bytes(4, "big"))
        previous_ms = end_ms
    data.extend(END)
    if len(data) > SLOT_BYTES:
        raise ValueError(f"song exceeds the {SLOT_BYTES // 4 - 1} events available in one slot")
    return data


def build_image(paths, bpm=120):
    """Return packed bytes up to the last score. None denotes an erased slot."""
    if not 1 <= len(paths) <= SLOT_COUNT:
        raise ValueError(f"specify 1 to {SLOT_COUNT} song slots")
    image = bytearray()
    for slot, path in enumerate(paths):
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
        raise ValueError("provide at least one non-empty song")
    return bytes(image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", nargs="*", type=Path, metavar="SCORE",
                        help="files in slot order; defaults to Steve and two original demo tunes")
    parser.add_argument("--bpm", type=int, default=120, help="quarter notes per minute (default 120)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="binary to flash at address 0")
    args = parser.parse_args()
    paths = [None if path == Path("-") else path for path in (args.scores or DEMO_SCORES)]
    try:
        image = build_image(paths, args.bpm)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(image)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    for slot, path in enumerate(paths):
        if path is not None:
            print(f"slot {slot:2d}  0x{slot * SLOT_BYTES:06x}  {path.name}")
    print(f"{args.output}: {len(image)} bytes")


if __name__ == "__main__":
    main()
