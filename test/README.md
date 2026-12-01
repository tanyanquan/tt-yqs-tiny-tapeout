# Simulate and listen

From the repository root, run these commands in Bash with Python 3.11, its venv module, GNU Make and Icarus Verilog installed.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r test/requirements.txt
cd test
make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

Open `output/eight-bars.wav`. The normal-speed test samples the observed transitions of `uo_out[7]` at 48 kHz. The WAV contains 768,000 mono samples covering 16 seconds from the cue. A low pin maps to silence and a high pin to half amplitude. To write the WAV elsewhere, run the following from `test/` with the same environment active.

```sh
WAV_PATH="$PWD/eight-bars.wav" make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

The tests read the note names and sixteenth-note lengths from `score/lead.txt` and calculate the expected pin edges using equal-tempered pitches and the 1 MHz clock. At 120 BPM, eight bars of 4/4 take 16 seconds. At double speed the same pitches take eight seconds. The tests check every audio edge and rest, measure pitch from rising edges within each note, and switch the speed input during playback to check that speed is latched at the cue.

At both speeds, a press on the last busy clock must be ignored and a press one clock later must restart the opening. The tests reset during the first sounding note of the replay and check that holding start through reset release keeps the pin silent. A further fast rendition checks a cue held continuously through the end of the phrase.

To inspect the pin trace, run `gtkwave tb.fst tb.gtkw` from `test/`. The trace omits the free-running clock to keep the waveform file compact.

For gate-level simulation, place the hardened project's functional netlist in `test/gate_level_netlist.v` and set `PDK_ROOT` to the directory containing `gf180mcuD/`. From `test/`, run the same score and pin checks against the cell models.

```sh
make -B SIM=icarus GATES=yes
python -m cocotb_tools.check_results results.xml
```
