"""Decode test_aquarium's big-endian RGB565 wire capture. Requires Pillow."""
from pathlib import Path
from PIL import Image

SIZE = (320, 240)
BYTES = 2 * SIZE[0] * SIZE[1]


def decode(data):
    if len(data) != BYTES:
        raise ValueError("Partial frame. Wait for the SPI simulation to finish.")
    # Pillow's BGR;16 decoder expects the low byte first.
    le = bytearray(BYTES)
    le[0::2], le[1::2] = data[1::2], data[0::2]
    return Image.frombytes("RGB", SIZE, bytes(le), "raw", "BGR;16")


if __name__ == "__main__":
    with Path("build/aquarium.rgb565").open("rb") as capture:
        images = [decode(frame) for frame in iter(lambda: capture.read(BYTES), b"")]
    if not images:
        raise ValueError("Empty SPI capture")
    # GIF delays are in units of 10 ms. Carry fractional ticks across frames.
    times = [round(i * 15.3601) * 10 for i in range(len(images) + 1)]
    images[0].save("build/aquarium.gif", save_all=True, append_images=images[1:],
                   duration=[b - a for a, b in zip(times, times[1:])], loop=0)
    print(f"Decoded {len(images)} frames into build/aquarium.gif")
