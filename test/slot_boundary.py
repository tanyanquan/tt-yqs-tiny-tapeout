"""Stream a deterministic WAV through the released encoder and ASIC pin model."""

from pathlib import Path
import random
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "score"))
from encode_pwm import encode_pwm


def main():
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "source.wav"
        with wave.open(str(wav), "wb") as audio:
            audio.setparams((1, 2, 44_100, 0, "NONE", "NONE"))
            audio.writeframes(random.Random(6783).randbytes(14_500 * 2))
        payload = encode_pwm(wav, slot=62, display="spinner")
        if len(payload) != 4 * (65_760 + 1) or payload[-4:] != bytes(4):
            raise ValueError("Expected 65,760 PWM frames and a stop word")
        (Path(tmp) / "clip.bin").write_bytes(payload)

        rtl = ["project.v", "aquarium.v", "flash_player.v", "steve_rom.v", "ttgf_le_poisson_steve_art.v"]
        subprocess.run(
            ["iverilog", "-g2012", "-s", "slot_boundary", "-o", "sim.vvp",
             ROOT / "test" / "slot_boundary.sv", *(ROOT / "src" / name for name in rtl)],
            cwd=tmp, check=True,
        )
        for delay in (1, 35, 120):
            subprocess.run(["vvp", "sim.vvp", f"+delay_ns={delay}"], cwd=tmp, check=True)


if __name__ == "__main__":
    main()
