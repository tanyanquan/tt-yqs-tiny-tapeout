"""Compare mapped GF180 cell areas. Run at the repository root."""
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
for name, top, params in [
    ("player", "tt_um_tanyanquan_le_poisson_steve", ""),
    ("combined", "aquarium_area", ""),
    ("builtin", "aquarium_area", "chparam -set ROM_ONLY 1 aquarium_area"),
]:
    script = build / f"area_{name}.ys"
    log = script.with_suffix(".log")
    script.write_text(f"""read_verilog src/project.v src/ttgf_le_poisson_steve_art.v src/flash_player.v src/steve_rom.v fpga/aquarium.v fpga/aquarium_area.v
{params}
synth -top {top} -flatten -noabc
dfflibmap -liberty {lib}
abc -liberty {lib} -dont_use gf180mcu_fd_sc_mcu7t5v0__nor4_1 -dont_use gf180mcu_fd_sc_mcu7t5v0__nor3_1
clean
stat -liberty {lib}
""", encoding="ascii")
    subprocess.run([args.yosys, "-ql", log.as_posix(), script.as_posix()], check=True)
    area = re.findall(r"Chip area for module .*?: ([0-9.]+)", log.read_text(encoding="utf-8"))
    print(f"{name}: {float(area[-1]):,.1f} um^2 (logic only)", flush=True)
