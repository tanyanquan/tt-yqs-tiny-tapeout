"""Regression tests for PWM payloads. Run with python score/test_pwm.py."""

from pathlib import Path
import tempfile
import unittest
import wave

from encode_pwm import display_track, encode_pwm


class PwmTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "clip.wav"

    def write(self, data, rate=32_000, width=1, channels=1):
        with wave.open(str(self.path), "wb") as wav:
            wav.setparams((channels, width, rate, 0, "NONE", ""))
            wav.writeframes(data)

    def test_interpolation_and_error_carry(self):
        # Four 32 kHz samples, unsigned PCM. Reference widths are differences
        # of rounded cumulative high times for an ideal piecewise-linear ramp.
        self.write(bytes([4, 128, 252, 128]))
        fast = [0, 6, 13, 19, 26, 32, 38, 45, 51, 58, 64, 70, 77,
                77, 70, 64, 58, 51, 45, 40, 40, 40, 40, 40, 40]
        normal = [0, 26, 51, 77, 102, 128, 154, 140, 116, 89, 80, 80, 80]
        for normal_mode, widths in [(False, fast), (True, normal)]:
            expected = b"".join(bytes([0xef, w, 0, 1]) for w in widths) + bytes(4)
            self.assertEqual(encode_pwm(self.path, 1, normal_mode), expected)

    def test_full_range_and_stop(self):
        for normal, ticks in [(False, 80), (True, 160)]:
            self.write(bytes([1, 128, 255, 255, 1]), 16_000_000 // ticks)
            widths = [0, ticks // 2, ticks, ticks, 0]
            frames = b"".join(bytes([0xef, w, 0, 1]) for w in widths)
            self.assertEqual(encode_pwm(self.path, 18, normal), frames + bytes(4))

    def test_downmix_silence_and_common_rates(self):
        for width in (2, 3, 4):
            for rate in (44_100, 48_000):
                sample = 1 << (8 * width - 2)
                pair = b"".join(v.to_bytes(width, "little", signed=True)
                                for v in (sample, -sample))
                self.write(pair * (rate // 100), rate, width, channels=2)
                self.assertEqual(encode_pwm(self.path, 1), b"\xef\x28\0\1" * 2000 + bytes(4))

    def test_stop_word_at_flash_boundary(self):
        # One record per input sample. Exactly one slot including the stop.
        self.write(bytes([128]) * 65535, 200_000)
        record = b"\xef\x28\0\1"
        self.assertEqual(encode_pwm(self.path, 63), record * 65535 + bytes(4))
        # Crossing into another slot adds no padding or intermediate stop.
        self.write(bytes([128]) * 65537, 200_000)
        self.assertEqual(encode_pwm(self.path, 62), record * 65537 + bytes(4))
        self.write(bytes([128]) * 65536, 200_000)
        with self.assertRaisesRegex(ValueError, "exceed"):
            encode_pwm(self.path, 63)

    def test_display(self):
        ramp = bytes([125, 143, 89, 179, 54, 214, 18, 250] + [125] * 7)
        self.assertEqual(display_track(ramp, 50, "linear"),
                         [0, 64, 96, 112, 120, 124, 126, 127, 126, 124, 120, 112, 96, 64, 0])
        codes = bytes([125, 135, 75, 250, 125, 125, 125])
        self.assertEqual(display_track(codes, 50, "mouth"), [64, 72, 92, 63, 92, 72, 64])
        self.assertEqual(display_track(codes, 50, "vu"), [0, 8, 72, 73, 72, 8, 0])
        self.assertEqual(display_track(bytes(31), 50, "spinner")[::5], [1, 2, 4, 8, 16, 32, 1])
        self.write(bytes([128] * 882 + [255] * 882 + [128]), 44100)
        for normal in (True, False):
            default = encode_pwm(self.path, 1, normal)
            block = 2000 if normal else 4000
            for mode, masks in [("letter", [0x77]*3), ("mouth", [64, 63, 92]), ("vu", [0, 73, 72]),
                                ("linear", [0, 127, 126]), ("blank", [0]*3), ("spinner", [1]*3)]:
                data = encode_pwm(self.path, 1, normal, mode)
                self.assertEqual(data[-4:], bytes(4))
                for n in range(1, 4):
                    self.assertEqual(data[n::4], default[n::4])
                self.assertEqual(data[:-4:4], bytes((masks[i // block] << 1) | 1
                                                   for i in range(len(default)//4 - 1)))

    def test_invalid_slot_or_wav(self):
        for slot in (-1, 0, 64):
            with self.assertRaisesRegex(ValueError, "slot"):
                encode_pwm(self.path, slot)
        self.write(b"")
        with self.assertRaisesRegex(ValueError, "empty"):
            encode_pwm(self.path, 1)
        self.write(b"\x80", 192_000)
        with self.assertRaisesRegex(ValueError, "PCM"):
            encode_pwm(self.path, 1, normal=True)
        self.write(bytes(20))
        self.path.write_bytes(self.path.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "truncated"):
            encode_pwm(self.path, 1)


if __name__ == "__main__":
    unittest.main()
