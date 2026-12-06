"""Estimate the GF180 logic area of the complete Tiny Tapeout design. Run at the repository root."""
import argparse
from pathlib import Path
import re
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("liberty", type=Path, help="GF180 7t5v0 Liberty file")
parser.add_argument("--yosys", default="yosys")
args = parser.parse_args()
build = Path("build")
build.mkdir(exist_ok=True)
lib = '"' + args.liberty.as_posix() + '"'
script = build / "area_asic.ys"
log = script.with_suffix(".log")
script.write_text(f"""read_verilog src/project.v src/ttgf_le_poisson_steve_art.v src/flash_player.v src/steve_rom.v src/aquarium.v
synth -top tt_um_tanyanquan_le_poisson_steve -flatten -noabc
dfflibmap -liberty {lib}
abc -liberty {lib} -dont_use gf180mcu_fd_sc_mcu7t5v0__nor4_1 -dont_use gf180mcu_fd_sc_mcu7t5v0__nor3_1
clean
stat -liberty {lib}
""", encoding="ascii")
subprocess.run([args.yosys, "-ql", log.as_posix(), script.as_posix()], check=True)
area = re.findall(r"Chip area for module .*?: ([0-9.]+)", log.read_text(encoding="utf-8"))
print(f"ASIC: {float(area[-1]):,.1f} um^2 (logic only)", flush=True)
