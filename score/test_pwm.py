"""Regression tests for PWM payloads. Run with python score/test_pwm.py."""

from pathlib import Path
import tempfile
import unittest
import wave

from encode_pwm import encode_pwm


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
        fast = [40, 43, 47, 50, 53, 56, 59, 62, 66, 68, 72, 75, 79,
                78, 75, 72, 69, 65, 63, 60, 60, 60, 60, 60, 60]
        normal = [80, 93, 106, 118, 132, 143, 157, 150, 138, 124, 120, 120, 120]
        for normal_mode, widths in [(False, fast), (True, normal)]:
            expected = b"".join(bytes([0x20, w, 0, 1]) for w in widths) + bytes(4)
            self.assertEqual(encode_pwm(self.path, 1, normal_mode), expected)

    def test_downmix_silence_and_common_rates(self):
        for width in (2, 3, 4):
            for rate in (44_100, 48_000):
                sample = 1 << (8 * width - 2)
                pair = b"".join(v.to_bytes(width, "little", signed=True)
                                for v in (sample, -sample))
                self.write(pair * (rate // 100), rate, width, channels=2)
                self.assertEqual(encode_pwm(self.path, 1), b"\x20\x3c\0\1" * 2000 + bytes(4))

    def test_stop_word_at_flash_boundary(self):
        # One record per input sample. Exactly one slot including the stop.
        self.write(bytes([128]) * 65535, 200_000)
        record = b"\x20\x3c\0\1"
        self.assertEqual(encode_pwm(self.path, 63), record * 65535 + bytes(4))
        # Crossing into another slot adds no padding or intermediate stop.
        self.write(bytes([128]) * 65537, 200_000)
        self.assertEqual(encode_pwm(self.path, 62), record * 65537 + bytes(4))
        self.write(bytes([128]) * 65536, 200_000)
        with self.assertRaisesRegex(ValueError, "exceed"):
            encode_pwm(self.path, 63)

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
