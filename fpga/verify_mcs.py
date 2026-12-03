"""Check a Vivado SPIx1 boot image against the Arty A7-100T bitstream and scores."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "score"))
from pack import DEMO_SCORES, encode_score


FLASH_BYTES = 16 * 1024 * 1024
SONG_BASE = 0x400000
SLOT_BYTES = 0x40000


def configuration(path):
    """Skip Vivado's tagged .bit header. SPIx1 stores the payload byte-for-byte."""
    data = path.read_bytes()
    header = bytes.fromhex("00090ff00ff00ff00ff0000001")
    if not data.startswith(header):
        raise ValueError("Invalid Xilinx bitstream header")
    offset = len(header)
    for tag in b"abcd":
        if offset + 3 > len(data) or data[offset] != tag:
            raise ValueError("Malformed bitstream metadata")
        length = int.from_bytes(data[offset + 1:offset + 3], "big")
        offset += 3
        if tag == ord("b") and data[offset:offset + length].rstrip(b"\0") != b"7a100tcsg324":
            raise ValueError("Expected a 7a100tcsg324 bitstream")
        offset += length
    if data[offset:offset + 1] != b"e":
        raise ValueError("Missing configuration payload")
    length = int.from_bytes(data[offset + 1:offset + 5], "big")
    payload = data[offset + 5:]
    if len(payload) != length or length > SONG_BASE or b"\xaa\x99\x55\x66" not in payload[:256]:
        raise ValueError("Invalid configuration length, byte order or sync word")
    return payload


def read_mcs(path, config_size):
    """Read Vivado's Intel HEX records. Only the gap after the .bit may be omitted."""
    image = bytearray(b"\xff") * FLASH_BYTES
    base = end = 0
    eof = False
    with path.open(encoding="ascii") as lines:
        for number, line in enumerate(lines, 1):
            if eof or not line.startswith(":"):
                raise ValueError(f"Unexpected MCS line {number}")
            record = bytes.fromhex(line[1:])
            if len(record) < 5 or len(record) != record[0] + 5 or sum(record) % 256:
                raise ValueError(f"Invalid length or checksum at MCS line {number}")
            address = int.from_bytes(record[1:3], "big")
            kind = record[3]
            data = record[4:-1]
            if kind == 4 and address == 0 and len(data) == 2:
                base = int.from_bytes(data, "big") << 16
            elif kind == 0:
                start = base + address
                if start < end or start + len(data) > FLASH_BYTES:
                    raise ValueError(f"Overlapping or out-of-range MCS data at line {number}")
                if start > end and (end < config_size or start > SONG_BASE):
                    raise ValueError(f"Missing MCS data at 0x{end:06X}")
                end = start + len(data)
                image[start:end] = data
            elif kind == 1 and address == 0 and not data:
                eof = True
            else:
                raise ValueError(f"Unexpected MCS record at line {number}")
    if not eof:
        raise ValueError("Missing MCS end-of-file record")
    if end != FLASH_BYTES:
        raise ValueError("MCS must include the song library through 0xFFFFFF")
    return image


def compare_image(label, actual, expected):
    if len(actual) != len(expected):
        raise ValueError(f"{label} has {len(actual)} bytes, expected {len(expected)}")
    if actual != expected:
        address = next(i for i in range(len(expected)) if actual[i] != expected[i])
        raise ValueError(f"{label} mismatch at 0x{address:06X}: expected {expected[address]:02X}, "
                         f"found {actual[address]:02X}")


def verify(directory, scores, readback=None):
    if len(scores) > 48 or not any(scores):
        raise ValueError("Expected at least one song in slots 16 through 63")
    bitstream = configuration(directory / "arty-100T.bit")
    songs = (directory / "songs.bin").read_bytes()
    if len(songs) != FLASH_BYTES - SONG_BASE:
        raise ValueError("Expected a 12 MiB songs.bin")
    expected = bytearray(b"\xff") * FLASH_BYTES
    expected[:len(bitstream)] = bitstream
    for slot, score in enumerate(scores, start=16):
        if score is None:
            continue
        address = slot * SLOT_BYTES
        packed = encode_score(score, 120)
        expected[address:address + len(packed)] = packed
        print(f"Slot {slot} at 0x{address:06X}: {score.name}, {len(packed)} bytes")
    if songs != expected[SONG_BASE:]:
        raise ValueError("songs.bin differs from the requested scores or erased padding")
    actual = read_mcs(directory / "arty-100T.mcs", len(bitstream))
    compare_image("MCS", actual, expected)
    print(f"Verified 16 MiB image, {len(bitstream)} configuration bytes at 0, "
          "songs at 0x400000 and erased padding")
    if readback is not None:
        compare_image("Flash readback", readback.read_bytes(), expected)
        print("Verified the complete flash readback against the image")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readback", type=Path, help="full raw flash readback from Vivado (.bin)")
    parser.add_argument("directory", type=Path, help="onboard build output directory")
    parser.add_argument("scores", nargs="*", help="same score paths and '-' gaps as build.tcl")
    args = parser.parse_args()
    paths = [None if name == "-" else Path(name) for name in args.scores]
    try:
        verify(args.directory, paths or DEMO_SCORES[1:], args.readback)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
