# Simulate and listen

From the repository root, run these commands in Bash on Linux or WSL with Python 3.11, its venv module, GNU Make and Icarus Verilog installed.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r test/requirements.txt
cd test
make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

Open `output/bringup.wav` to hear A4, rest, A4, E5 at 120 BPM. The normal-speed test samples the observed transitions on `uo_out[7]` at 48 kHz. Low maps to PCM silence, high to half amplitude. The file contains 96,000 mono samples covering two seconds from the cue. To regenerate it at a different path, run the following from `test/` with the same environment active.

```sh
WAV_PATH="$PWD/bringup.wav" make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

The tests measure pitch from rising edges and compare every output transition to the expected quarter-note timing at 120 and 240 BPM. They exercise a speed change after the cue, a held start, release and replay, and reset during a sounding note. E5 finishes with the pin already low. Two additional runs at each tempo identify the last busy clock and first legal restart through the start and audio pins.

To inspect the external signals, run `gtkwave tb.fst tb.gtkw` from `test/`. The pin trace omits the free-running clock to keep the file compact.

For gate-level simulation, place the hardened project's functional netlist in `test/gate_level_netlist.v` and set `PDK_ROOT` to the directory containing `gf180mcuD/`. From `test/`, run the same checks against the cell models.

```sh
make -B SIM=icarus GATES=yes
python -m cocotb_tools.check_results results.xml
```
