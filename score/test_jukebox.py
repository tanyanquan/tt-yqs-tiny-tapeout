"""Check the jukebox against the Arty readback and the player's record format."""

import hashlib
import json
import struct
import unittest

from zipfile import ZipFile

from jukebox import SOURCE, build_guide, build_image


class JukeboxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = build_image()

    def stream(self, slot):
        start = (slot - 16) * 0x40000
        used = self.image[start:start + 0x40000].rstrip(b"\xff")
        self.assertGreaterEqual(len(used), 8)
        self.assertEqual(len(used) % 4, 0)
        self.assertEqual(used[-4:], bytes(4))
        return used[:-4]

    def test_arty_song_region(self):
        self.assertEqual(len(self.image), 12 * 1024 * 1024)
        # SHA-256 of addresses 0x400000 through 0xffffff, excluding the boot area.
        self.assertEqual(hashlib.sha256(self.image).hexdigest(),
                         "46789bd778805bf45df774ec1dc3a1a7cf60845e6cef3123c091bb4924f85343")

    def test_download(self):
        with ZipFile(SOURCE / "Steve-Hits.zip") as bundle:
            self.assertEqual(bundle.read("songs-from-0x400000.bin"), self.image)
            self.assertEqual(bundle.read("Steve-Hits.html"), build_guide().encode("utf-8"))

    def test_medleys(self):
        classical = list(range(16, 30))
        folk = list(range(32, 46))
        party = list(range(48, 62))
        mixes = {30: classical[:7], 31: classical, 46: folk[:7], 47: folk,
                 62: party, 63: classical + folk + party}
        for slot, sources in mixes.items():
            with self.subTest(slot=slot):
                self.assertEqual(self.stream(slot), b"".join(map(self.stream, sources)))

    def test_switch_guide_and_normal_speed_preview(self):
        data = build_guide().split("const songs = ", 1)[1]
        songs, _ = json.JSONDecoder().raw_decode(data)
        self.assertEqual(sorted(s["slot"] for s in songs), [0, *range(16, 64)])
        for song in songs:
            slot = song["slot"]
            with self.subTest(slot=slot):
                if slot == 0:
                    self.assertEqual(song["seconds"], 16)
                    self.assertAlmostEqual(song["events"][0][0], 500_000 / 1517, places=4)
                    continue
                records = list(struct.iter_unpack(">HH", self.stream(slot)))
                self.assertEqual(len(song["events"]), len(records))
                total = 0
                for (tone, units), (hz, seconds) in zip(records, song["events"]):
                    self.assertTrue(2 <= units < 0xffff)  # No PWM, erased words or early stops.
                    period = tone & 0x1fff
                    self.assertEqual(bool(tone >> 13), bool(period))
                    self.assertAlmostEqual(hz, 500_000 / period if period else 0, places=4)
                    self.assertAlmostEqual(seconds, units * 0.00016)
                    total += units
                self.assertAlmostEqual(song["seconds"], total * 0.00016)
