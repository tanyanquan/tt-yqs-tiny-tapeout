"""Encode PCM WAV as a contiguous flash payload for the 16 MHz player.

Use S2 ON (200 kHz), or --normal and S2 OFF (100 kHz). Program the
output at the printed offset. Every occupied slot belongs to the clip.
"""

import argparse
from pathlib import Path
import struct
import wave

from pack import END, SLOT_BYTES, SLOT_COUNT


def mono_samples(wav):
    """Sum the channels in bounded blocks. Peak normalization removes the gain."""
    width = wav.getsampwidth()
    channels = wav.getnchannels()
    frame_bytes = channels * width
    remaining = wav.getnframes()
    while remaining:
        count = min(remaining, 4096)
        raw = wav.readframes(count)
        if len(raw) != count * frame_bytes:
            raise ValueError("truncated WAV data")
        if width == 3:
            samples = (int.from_bytes(raw[i:i + 3], "little", signed=True)
                       for i in range(0, len(raw), 3))
            for _ in range(count):
                yield sum(next(samples) for _ in range(channels))
        else:
            fmt = "<" + str(channels) + {1: "B", 2: "h", 4: "i"}[width]
            bias = 128 * channels if width == 1 else 0
            for frame in struct.iter_unpack(fmt, raw):
                yield sum(frame) - bias
        remaining -= count


def encode_pwm(path, slot, normal=False):
    """Return a compact big-endian payload, including exactly one stop word."""
    if not 1 <= slot < SLOT_COUNT:
        raise ValueError("choose an external start slot from 1 through 63")
    ticks = 160 if normal else 80
    carrier = 16_000_000 // ticks
    with wave.open(str(path), "rb") as wav:
        rate = wav.getframerate()
        if wav.getsampwidth() not in (1, 2, 3, 4) or not 0 < rate <= carrier:
            raise ValueError(f"use 8/16/24/32-bit integer PCM at up to {carrier} Hz")
        if not wav.getnframes():
            raise ValueError("empty WAV")
        # Round up to a whole carrier period, reserving the final zero word.
        frames = (wav.getnframes() * carrier + rate - 1) // rate
        if (frames + 1) * 4 > (SLOT_COUNT - slot) * SLOT_BYTES:
            raise ValueError(f"clip and stop word exceed available flash from slot {slot}")
        peak = max(map(abs, mono_samples(wav))) or 1
        wav.rewind()
        codes = bytearray(round(125 + 124 * x / peak) for x in mono_samples(wav))
    codes.append(codes[-1])  # Hold the final sample until its interval ends.

    # Each record restarts high. A half-period of at least half the frame
    # prevents a second toggle. Map code 125 (silence) to 75% duty, and
    # codes 0..250 to 50..100%. Carry sub-clock error between records.
    scale = 500 * carrier
    residual = scale // 2
    payload = bytearray(4 * frames)
    for i in range(frames):
        left, frac = divmod(i * rate, carrier)
        sample = codes[left] * (carrier - frac) + codes[left + 1] * frac
        extra, residual = divmod(sample * ticks + residual, scale)
        width = ticks // 2 + extra
        struct.pack_into(">I", payload, 4 * i, 0x20000001 | (width << 16))
    payload.extend(END)
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wav", type=Path, help="PCM WAV, downmixed and peak-normalized")
    parser.add_argument("--slot", type=int, required=True, help="start selector (1–63)")
    parser.add_argument("--normal", action="store_true", help="100 kHz with S2 OFF")
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.output.resolve() == args.wav.resolve():
            raise ValueError("choose an output different from the input WAV")
        data = encode_pwm(args.wav, args.slot, args.normal)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data)
    except (EOFError, OSError, ValueError, wave.Error) as exc:
        parser.exit(1, f"{parser.prog}: {exc or 'invalid WAV'}\n")
    last = args.slot + (len(data) - 1) // SLOT_BYTES
    print(f"{args.output}: {len(data)} bytes, slots {args.slot}–{last}, "
          f"program at 0x{args.slot * SLOT_BYTES:06x}, S2 {'OFF' if args.normal else 'ON'}")


if __name__ == "__main__":
    main()
