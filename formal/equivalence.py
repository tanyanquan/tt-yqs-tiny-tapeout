"""Compare current RTL with a GF180 tt_submission. Run from repository root."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

TOP = "tt_um_tanyanquan_le_poisson_steve"
LIB = "gf180mcu_fd_sc_mcu7t5v0"
OUT = Path("build/formal/lec")
# Additional induction witnesses. The real chip outputs remain in the miter.
FIELDS = {
    "segments": 7, "active_event": 1, "sounding": 1, "pwm": 1, "phase": 4,
    "select_n": 1, "previous_start": 1, "fast": 1, "bit_index": 5,
    "steve_index": 6, "half_left": 13, "settling": 1,
    "half_period": 13, "shift": 32, "ticks_left": 8, "units_left": 16,
}
PLAYER_BITS = sum(FIELDS.values()) + 4
DISPLAY_FIELDS = {"state": 4, "phase": 6, "x": 8, "y": 7, "frame": 7, "mouth": 1}
DISPLAY_BITS = sum(DISPLAY_FIELDS.values())
DISPLAY_END = PLAYER_BITS + DISPLAY_BITS
TFT = ("tft_cs_n", "tft_sck", "tft_mosi", "tft_dc", "tft_rst_n")
# The silent aquarium hides audio on both headers. Compare its registered
# value too, since it gates the PWM countdown even when no pin carries it.
TOP_FIELDS = ("audio", "flash_clk", "start_sync", "start_meta", "dual_reset", "lcd_with_audio", *TFT)
TOP_BITS = DISPLAY_END + len(TOP_FIELDS)


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one occurrence of {old!r}. Review proof mapping.")
    return text.replace(old, new)


def reference():
    player = Path("src/flash_player.v").read_text()
    player = replace(player, "module flash_player (",
                     f"module flash_player (output [{PLAYER_BITS-1}:0] probe,")
    fields = ", ".join(FIELDS)
    player = replace(player, "endmodule",
                     "assign probe = {" + fields + ", 4'b0001 << state};\nendmodule")
    display = Path("src/aquarium.v").read_text()
    display = replace(display, "module aquarium (",
                      f"module aquarium (output [{DISPLAY_BITS-1}:0] probe,")
    display = replace(display, "endmodule",
                      "assign probe = {" + ", ".join(DISPLAY_FIELDS) + "};\nendmodule")
    rtl = Path("src/project.v").read_text()
    rtl = replace(rtl, f"module {TOP} (", f"module gold (output [{TOP_BITS-1}:0] probe,")
    rtl = replace(rtl, "(* keep *) ttgf_le_poisson_steve_art fish_art ();", "")
    rtl = replace(rtl, "flash_player player (",
                  f"flash_player player (.probe(probe[{PLAYER_BITS-1}:0]),")
    rtl = replace(rtl, "aquarium display (",
                  f"aquarium display (.probe(probe[{DISPLAY_END-1}:{PLAYER_BITS}]),")
    rtl = replace(rtl, "endmodule",
                  f"assign probe[{TOP_BITS-1}:{DISPLAY_END}] = "
                  "{" + ", ".join(TOP_FIELDS) + "};\nendmodule")
    return rtl + "\n" + player + "\n" + display


def implementation(net):
    net = replace(net, "ttgf_le_poisson_steve_art fish_art ();", "")
    net = re.sub(rf" {LIB}__(?:fill\w*|endcap) [^;]*;", "", net)
    net = re.sub(r",\s*\.(?:VDD|VNW)\(VPWR\)|,\s*\.(?:VSS|VPW)\(VGND\)", "", net)
    net = re.sub(r"\s+(?:VPWR|VGND),| inout (?:VPWR|VGND);", "", net)
    if "VPWR" in net or "VGND" in net:
        raise ValueError("Unexpected power connectivity")
    net = replace(net, f"module {TOP} (clk,", "module gate (probe,clk,")
    net = replace(net, " input clk;", f" output [{TOP_BITS-1}:0] probe;\n input clk;")
    probes = list(TOP_FIELDS)
    # Flattening can retain the instance port instead of its top-level alias.
    for name in TFT:
        if not re.search(rf"\bwire\s+{name}\s*;", net):
            probes[probes.index(name)] = f"\\display.{name} "
    # The display FSM retains its binary RTL encoding (fsm_encoding="none").
    # Yosys can keep the drawing coordinates and initialization address
    # instead of the equivalent scan-counter names after flattening.
    aliases = {("phase", 5): "address[0]"}
    aliases.update({("x", i): f"address[{i+1}]" for i in range(3)})
    aliases.update({("x", i): f"col[{i-2}]" for i in range(3, 8)})
    aliases.update({("y", i): f"row[{i-2}]" for i in range(2, 7)})
    for name, width in DISPLAY_FIELDS.items():
        for i in reversed(range(width)):
            suffix = f"[{i}]" if width > 1 else ""
            signal = f"\\display.{name}{suffix} "
            if f"wire {signal};" not in net and (name, i) in aliases:
                signal = f"\\display.{aliases[name, i]} "
            probes.append(signal)
    for name, width in FIELDS.items():
        name = "steve.index" if name == "steve_index" else name
        for i in reversed(range(width)):
            suffix = f"[{i}]" if width > 1 else ""
            probes.append(f"\\player.{name}{suffix} ")
    # Routed one-hot bit indices for READY, RECEIVE, COMMAND, IDLE respectively.
    probes.extend(f"\\player.state[{i}] " for i in (3, 1, 2, 0))
    return replace(net, "endmodule", "assign probe={" + ",".join(probes) + "};\nendmodule")


def library(gf, net):
    header = (gf / "liberty" / f"{LIB}__tt_025C_3v30.lib").read_text().rstrip()
    cells = sorted(set(re.findall(rf"{LIB}__\w+", net)))
    if not header.endswith("}") or not cells:
        raise ValueError("Missing library or standard cells")
    with (OUT / "cells.lib").open("w") as dest:
        dest.write(header[:-1])
        for cell in cells:
            path, = (gf / "cells").glob(f"*/{cell}__tt_025C_3v30.lib")
            dest.write(path.read_text())
        dest.write("\n}\n")


def run(source, negative=False):
    (OUT / "gold.v").write_text(source)
    log = OUT / ("negative.log" if negative else "proof.log")
    with log.open("w") as stream:
        result = subprocess.run(["yosys", "-Q", "equivalence.ys"], cwd=OUT,
                                stdout=stream, stderr=subprocess.STDOUT)
    text = log.read_text()
    if negative:
        if result.returncode and "model found for base case: FAIL!" in text:
            print("PASS: inverted segment A was detected")
            return
    elif result.returncode == 0 and "Induction step proven: SUCCESS!" in text:
        print("PASS: RTL and netlist equivalent after reset")
        return
    raise SystemExit(f"Unexpected proof result. See {log}\n{text[-12000:]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path, help="root of unpacked tt_submission artifact")
    parser.add_argument("gf", type=Path, help="GF180 7-track cell library checkout")
    args = parser.parse_args()
    submission = args.artifact / "tt_submission"
    print("Artifact commit:", json.loads((submission / "commit_id.json").read_text())["commit"])
    for name in ("aquarium.v", "flash_player.v", "project.v", "steve_rom.v", "ttgf_le_poisson_steve_art.v"):
        if (args.artifact / "src" / name).read_bytes() != (Path("src") / name).read_bytes():
            raise SystemExit(f"Stale artifact: {name} differs")
    OUT.mkdir(parents=True, exist_ok=True)
    gate = implementation((submission / f"{TOP}.v").read_text())
    library(args.gf, gate)
    (OUT / "gate.v").write_text(gate)
    shutil.copy("formal/equivalence.ys", OUT)
    shutil.copy("src/steve_rom.v", OUT)
    gold = reference()
    run(replace(gold, ": segments};", ": (segments ^ 7'd1)};"), negative=True)
    run(gold)
