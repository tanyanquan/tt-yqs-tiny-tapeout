"""Check score timing independently of the generated Verilog."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pack import encode_score, SCORE_DIR


class ScoreTest(unittest.TestCase):
    def test_demo_scores(self):
        for name, seconds in [("lead", 16), ("harbor_lights", 8), ("bubble_trail", 4)]:
            data = encode_score(SCORE_DIR / (name + ".txt"), 120)
            self.assertEqual(data[-4:], bytes(4))
            units = [int.from_bytes(data[i:i+2], "big") for i in range(2, len(data)-4, 4)]
            self.assertGreaterEqual(min(units), 2)
            self.assertEqual(sum(units) * 160, seconds * 1_000_000)
            if name == "lead":
                self.assertEqual(data[:4], bytes.fromhex("a5 ed 0c 35"))
                self.assertEqual(data.count(bytes.fromhex("86 a7 30 d4")), 1)  # tied D4

    def test_one_unit_is_reserved_for_pwm(self):
        with TemporaryDirectory() as tmp:
            score = Path(tmp) / "short.txt"
            for name in ("A7", "A4", "E4", "R"):
                with self.subTest(name=name):
                    score.write_text(f"{name}:1 R:15\n")
                    with self.assertRaisesRegex(ValueError, f"bar 1: {name}.*reserved for PWM"):
                        encode_score(score, 93750)
                    self.assertEqual(encode_score(score, 46875)[2:4], bytes.fromhex("00 02"))
            # At 1.5 units per tick, rounded endpoints are 2 then 3.
            score.write_text("E4:1 R:1 A4:14\n")
            with self.assertRaisesRegex(ValueError, "bar 1: R.*reserved for PWM"):
                encode_score(score, 62500)

    def test_cumulative_rounding(self):
        with TemporaryDirectory() as tmp:
            score = Path(tmp) / "score.txt"
            score.write_text(("R:1 " * 16 + "\n") * 10)
            data = encode_score(score, 137)
            elapsed = 0
            for i in range(160):
                elapsed += int.from_bytes(data[4*i:4*i+4], "big")
                ideal_us = (i + 1) * 15_000_000 / 137
                self.assertLessEqual(abs(elapsed * 160 - ideal_us), 80)
