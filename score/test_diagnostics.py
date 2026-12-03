"""Check the external Pmod diagnostic image independently of the generator."""

import unittest

from diagnostics import build_diagnostics


class DiagnosticTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = build_diagnostics()

    def slot(self, number):
        return self.image[number * 0x40000:(number + 1) * 0x40000]

    def test_image_and_stops(self):
        self.assertEqual(len(self.image), 1 << 24)
        lengths = {1: 1, 2: 8, 3: 4, 4: 50000, 5: 54000, 6: 50000, 7: 50002, 63: 3}
        for n in range(64):
            with self.subTest(slot=n):
                data = self.slot(n)
                end = 4 * lengths.get(n, 0)
                if n in lengths:
                    self.assertEqual(data[end:end + 4], bytes(4))
                    end += 4
                self.assertEqual(data[end:].count(255), len(data) - end)

    def test_notes(self):
        self.assertEqual(self.slot(1)[:4], bytes.fromhex("2470 30d4"))
        scale = self.slot(2)[:32]
        self.assertEqual([b >> 5 for b in scale[::4]], [1, 2, 3, 4, 5, 6, 7, 0])
        self.assertEqual([scale[i:i+2] for i in range(2, 32, 4)], [bytes.fromhex("0c35")] * 8)
        self.assertEqual(self.slot(3)[:16], bytes.fromhex("2470 0c35 0000 0c35") * 2)
        self.assertEqual(self.slot(63)[:12], bytes.fromhex("63bc 061b a2f6 061a e27e 0c35"))

    def test_pwm_and_mixed(self):
        sine = self.slot(4)[:200000]
        self.assertEqual(sine, sine[:800] * 250)
        self.assertEqual(sine[1:800:200], bytes([40, 60, 40, 20]))
        self.assertEqual(sine[:800:4], bytes([0x20]) * 200)
        self.assertEqual(sine[2:800:4], bytes(200))
        self.assertEqual(sine[3:800:4], bytes([1]) * 200)
        for i in range(9):
            step = self.slot(5)[i * 24000:(i + 1) * 24000]
            self.assertEqual(step, bytes([0x20, 10 * i, 0, 1]) * 6000)
        self.assertEqual(self.slot(6)[:200000], bytes.fromhex("2000 0001 2050 0001") * 25000)
        self.assertEqual(self.slot(7)[:200008],
                         bytes.fromhex("63bc 186a") + sine + bytes.fromhex("a2f6 186a"))
