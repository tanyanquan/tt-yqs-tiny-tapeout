"""Build Steve's 48-slot data-only flash image and offline switch guide."""

import json
import re
import struct
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from pack import END, SLOT_BYTES, SLOT_COUNT, encode_score
from score_parser import SCORE, half_reload, midi_note


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "jukebox"
OUTPUT = ROOT / "build" / "jukebox"
FIRST_SLOT = 16
TUNES = [*range(16, 30), *range(32, 46), *range(48, 62)]
MEDLEYS = {
    30: ("Classical sampler", TUNES[:7]),
    31: ("The concert hall", TUNES[:14]),
    46: ("Folk sampler", TUNES[14:21]),
    47: ("The folk collection", TUNES[14:28]),
    62: ("Singalongs & festive favourites", TUNES[28:]),
    63: ("Play all 42", TUNES),
}


def encode_melody(notes, bpm):
    """Pack an unbarred sixteenth-note sequence, leaving the stop to the caller."""
    if type(bpm) is not int or bpm <= 0:
        raise ValueError("Expected a positive integer BPM")
    tokens = []
    for token in notes.split():
        match = re.fullmatch(r"(R|[A-G][#b]?[0-9]):([1-9][0-9]*)", token)
        if not match:
            raise ValueError(f"Invalid jukebox event {token!r}")
        tokens.append((match[1], int(match[2])))
    if not any(name != "R" for name, _ in tokens):
        raise ValueError("A melody must contain at least one note")

    data = bytearray()
    elapsed = previous = 0
    for i, (name, ticks) in enumerate(tokens):
        # Round absolute boundaries as in pack.py, including pickups and waltzes.
        elapsed += ticks
        end = (93_750 * elapsed + bpm // 2) // bpm
        duration = end - previous
        previous = end
        tone = gap = 0
        if name != "R":
            period = half_reload(midi_note(name)) + 1
            if period > 8191:
                raise ValueError(f"Half-period too long for {name}")
            tone = (("ABCDEFG".index(name[0]) + 1) << 13) | period
            # Take the articulation gap out of the note, keeping the beat intact.
            following = tokens[i + 1][0] if i + 1 < len(tokens) else "R"
            if following == name:
                gap = min(duration // 8, 175)
            elif following != "R":
                gap = min(duration // 16, 75)
            if gap == 1:
                gap = 0  # One unit is reserved for PWM.
        if not 2 <= duration - gap <= 65_534:
            raise ValueError(f"Unrepresentable note duration at {name}:{ticks}")
        data.extend(struct.pack(">HH", tone, duration - gap))
        if gap:
            data.extend(struct.pack(">HH", 0, gap))
    data.extend(struct.pack(">HH", 0, 3750))  # 600 ms between tunes.
    return bytes(data)


def library():
    """Return title, credit, collection and unterminated records by slot."""
    songs = {}
    for entry in json.loads((SOURCE / "melodies.json").read_text(encoding="utf-8")):
        slot = entry["slot"]
        if type(slot) is not int or slot not in TUNES or slot in songs:
            raise ValueError(f"Invalid or duplicate melody slot {slot}")
        group = ("Classical" if slot < 32 else "Folk" if slot < 48 else
                 "Singalongs" if slot < 55 else "Festive")
        records = encode_melody(entry["notes"], entry["bpm"])
        songs[slot] = (entry["title"], entry["credit"], group, records)
    if missing := set(TUNES) - songs.keys():
        raise ValueError(f"Missing melody slots {sorted(missing)}")
    for slot, (title, members) in MEDLEYS.items():
        label = "all three banks" if slot == 63 else f"slots {members[0]}–{members[-1]}"
        records = b"".join(songs[n][3] for n in members)
        songs[slot] = (title, f"{len(members)} tunes · {label}", "Medleys", records)
    return songs


def build_image():
    image = bytearray(b"\xff" * ((SLOT_COUNT - FIRST_SLOT) * SLOT_BYTES))
    for slot, (_, _, _, records) in library().items():
        payload = records + END
        if len(payload) > SLOT_BYTES:
            raise ValueError(f"Slot {slot} exceeds {SLOT_BYTES} bytes including its stop")
        start = (slot - FIRST_SLOT) * SLOT_BYTES
        image[start:start + len(payload)] = payload
    return bytes(image)


def build_guide():
    songs = library()
    songs[0] = ("Le Poisson Steve", "Tomo · built into the FPGA", "Built-in",
                encode_score(SCORE, 120)[:-4])
    tracks = []
    for slot, (title, credit, group, records) in sorted(songs.items()):
        events = []
        total = 0
        for tone, units in struct.iter_unpack(">HH", records):
            period = tone & 0x1fff
            hz = round(500_000 / period, 5) if period else 0
            events.append([hz, units * 160 / 1_000_000])
            total += units
        tracks.append(dict(slot=slot, title=title, credit=credit, group=group,
                           seconds=total * 160 / 1_000_000, events=events))
    template = (SOURCE / "guide.template.html").read_text(encoding="utf-8")
    if template.count("__TRACKS__") != 1:
        raise ValueError("Expected one track list in the switch guide template")
    return template.replace("__TRACKS__", json.dumps(tracks).replace("<", r"\u003c"))


if __name__ == "__main__":
    image = build_image()
    guide = build_guide()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "songs-from-0x400000.bin").write_bytes(image)
    (OUTPUT / "Steve-Hits.html").write_text(guide, encoding="utf-8", newline="\n")
    with ZipFile(OUTPUT / "Steve-Hits.zip", "w") as bundle:
        for name in ("Steve-Hits.html", "songs-from-0x400000.bin"):
            entry = ZipInfo(name)
            entry.create_system = 3
            bundle.writestr(entry, (OUTPUT / name).read_bytes(), compress_type=ZIP_DEFLATED)
    print(f"Wrote {len(image)} bytes for offset 0x400000, guide and ZIP to {OUTPUT}")
