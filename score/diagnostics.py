"""Generate a full 16 MiB diagnostic image for an external QSPI Pmod."""

import argparse
from math import sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

from encode_pwm import LETTER_A, pwm_header
from pack import END, SLOT_BYTES, SLOT_COUNT, encode_score


def pwm(width):
    """One raw 200 kHz frame. Test patterns need exact widths without normalization."""
    if not 0 <= width <= 80:
        raise ValueError("expected 0 to 80 high clocks")
    return bytes((pwm_header(LETTER_A), width, 0, 1))


def build_diagnostics():
    # Use the standard score packer for pitch, spelling and duration rounding.
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "bar.txt"

        def score(notes, bpm=120):
            path.write_text(notes, encoding="ascii")
            return encode_score(path, bpm)[:-4]  # Append one stop after each complete test.

        sustained = score("A4:16")
        scale = score("A4:4 B4:4 C5:4 D5:4\nE5:4 F5:4 G5:4 R:4")
        rests = score("A4:4 R:4 A4:4 R:4")
        pair = score("C5:8 E5:8")
        jingle = score("C5:4 E5:4 G5:8", 240)

    # 200 carrier frames per 1 kHz period. Keep the sine at half amplitude.
    sine = b"".join(pwm(round(40 + 20 * sin(tau * i / 200))) for i in range(200)) * 250
    streams = {
        1: sustained,
        2: scale,
        3: rests,
        4: sine,
        5: b"".join(pwm(width) * 6000 for width in range(0, 81, 10)),
        6: (pwm(0) + pwm(80)) * 25000,
        7: pair[:4] + sine + pair[4:],
        63: jingle,
    }
    image = bytearray(b"\xff") * (SLOT_BYTES * SLOT_COUNT)
    for slot, stream in streams.items():
        payload = stream + END
        if len(payload) > SLOT_BYTES:
            raise ValueError(f"diagnostic exceeds slot {slot}")
        start = slot * SLOT_BYTES
        image[start:start + len(payload)] = payload
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        image = build_diagnostics()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(image)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    print(f"{args.output}: {len(image)} bytes, external Pmod only, offset 0.")
    print("Replaces all flash data. Back up first. See score/diagnostics.md before use.")


if __name__ == "__main__":
    main()
