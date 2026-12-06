"""Regenerate the 27 × 18 µm GF180MCU fish macro. Requires python-gdsii and Pillow.

The fish swims toward an eighth note. Each mark is an isolated Metal4 square
on a 1 µm grid. Change the mask to redraw it; keep the size aligned to the LEF.
"""

import argparse
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from gdsii.elements import Boundary
from gdsii.library import Library
from gdsii.structure import Structure
from PIL import Image, ImageDraw


NAME = "ttgf_le_poisson_steve_art"
ART = (
    ".........................",
    ".....................###.",
    ".....................#.#.",
    "..........##.........#...",
    ".........####.......##...",
    ".......##########........",
    "#.....########..###......",
    "##...####.####..####.....",
    "########.###..#######....",
    "########.###..####.......",
    "##...####....######......",
    "#.....##########.........",
    "........#....#...........",
    ".......#......#..........",
    "......##......###........",
    ".........................",
)
# GDS coordinates below are in nanometres (1 nm database unit, 1 µm user unit).
CELL_WIDTH = 27_000
CELL_HEIGHT = 18_000
PITCH = 1_000
PIXEL = 650
BORDER = 1_000


def rectangle(layer, x, y, width, height):
    points = [(x, y), (x + width, y), (x + width, y + height),
              (x, y + height), (x, y)]
    return Boundary(layer, 0, points)


def main(check):
    # Fixed timestamps make the checked-in GDS reproducible.
    stamp = datetime(2026, 12, 2, tzinfo=timezone.utc)
    name = NAME.encode("ascii")
    lib = Library(600, name, 1e-9, 1e-3, mod_time=stamp, acc_time=stamp)
    fish = Structure(name, mod_time=stamp, acc_time=stamp)
    fish.append(rectangle(0, 0, 0, CELL_WIDTH, CELL_HEIGHT))  # PR_bndry
    if len(ART) * PITCH + 2 * BORDER != CELL_HEIGHT:
        raise ValueError("Artwork height does not match the macro")
    for row, pixels in enumerate(reversed(ART)):
        if len(pixels) * PITCH + 2 * BORDER != CELL_WIDTH or set(pixels) - {".", "#"}:
            raise ValueError("Artwork row does not match the macro")
        for column, mark in enumerate(pixels):
            if mark == "#":
                inset = BORDER + (PITCH - PIXEL) // 2
                fish.append(rectangle(46, inset + PITCH * column,
                                       inset + PITCH * row, PIXEL, PIXEL))
    lib.append(fish)
    directory = Path(__file__).parent
    layout = BytesIO()
    lib.save(layout)

    # Draw the checked-in preview from the actual layout coordinates. One screen
    # pixel spans 50 nm; the orange indicates Metal4 and has no physical meaning.
    preview = Image.new("RGB", (CELL_WIDTH // 50, CELL_HEIGHT // 50), "#181c22")
    draw = ImageDraw.Draw(preview)
    for shape in fish:
        if shape.layer == 46:
            x0, y0 = shape.xy[0]
            x1, y1 = shape.xy[2]
            draw.rectangle((round(x0 / 50), round((CELL_HEIGHT - y1) / 50),
                            round(x1 / 50) - 1, round((CELL_HEIGHT - y0) / 50) - 1),
                           fill="#ff9a48")

    gds_path = directory / f"{NAME}.gds"
    image_path = directory / "fish.png"
    if check:
        if gds_path.read_bytes() != layout.getvalue():
            raise SystemExit("GDS does not match the fish mask.")
        with Image.open(image_path) as saved:
            if saved.size != preview.size or saved.convert("RGB").tobytes() != preview.tobytes():
                raise SystemExit("PNG does not match the fish mask.")
    else:
        gds_path.write_bytes(layout.getvalue())
        preview.save(image_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the GDS and preview to the mask")
    args = parser.parse_args()
    main(args.check)
