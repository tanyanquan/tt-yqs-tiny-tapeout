# Simulate built-in Steve and the SPI song library

From the repository root, run the following with Python 3.11, GNU Make and Icarus Verilog installed.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r test/requirements.txt
python score/generate_steve_rom.py --check
cd test
make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

The RTL Makefile also runs the score and PWM encoder tests. To run those alone from the repository root, use `python -m unittest discover -s score`.

The tests exercise the chip through its Tiny Tapeout pins at a fixed 16 MHz. During RTL simulation slot 0 plays all eight bars from the on-chip ROM with MISO floating at normal speed. It plays again at double speed with a different score deliberately stored at flash address zero. Both runs measure every sounding pitch, check letters and rests against `score/lead.txt`, verify the sustained D4 that crosses a bar line, and watch for any change on flash CS or SCK. The phrase lasts 16 seconds at normal speed and 8 seconds at double speed.

The commands above also generate `test/output/eight-bars.wav` (path relative to the repo root). The test timestamps transitions on `uo_out[7]` and resamples them at 48 kHz as 8-bit mono PCM. A low pin maps to digital silence (128) and a high pin to 192. The file starts when the player loads the first event, one 16 MHz clock after accepting the synchronized cue. This preserves any written opening rest. Steve starts immediately on E4.

To regenerate just the normal-speed WAV after setup, run these commands from `test/`.

```sh
make -B SIM=icarus COCOTB_TEST_FILTER=builtin_steve_without_flash
python -m cocotb_tools.check_results results.xml
```

For the external slots, the testbench supplies a mode-0 SPI NOR model. It samples MOSI on rising SCK, drives MISO after falling SCK, decodes a 03h command with a 24-bit address, and returns sequential bytes. Unprogrammed bytes read as FFh. The tests check both PSRAM chip selects, /WP, /HOLD and the MISO output-enable mask while flash is selected.

- A hand-encoded song in slot 63 checks address FC0000h, note pitch, note and rest durations at both speeds, and replay after releasing the cue.
- A score packed into slot 3 begins with a nominal 125 ms rest (781 units, 124.96 ms). The test measures the first audio edge from the cue, then checks that D-flat and C-sharp both have a 1804 µs half-period while the digit changes from `d` to `C`.
- `pwm_stream_at_16mhz` sweeps every nonconstant width at both 200 kHz and 100 kHz, with a 35 ns simulated MISO delay after falling SCK. It checks pulse and frame timing through the Tiny Tapeout pins. This exercises the ASIC interface. The Arty wrapper and physical board delays are outside this simulation.
- `mixed_records_at_16mhz` checks every audio edge when one flash read alternates between notes, PWM and a rest. It covers repeated 0% and 100% frames, one-clock pulses, the 160/161 width boundary, a different letter and a two-unit A at both speeds. A zero-width PWM frame keeps playing, while a zero-period sounding note ends the read.
- Empty, erased and invalid records end playback. Reset is exercised midway through an address and during a sounding note. The tests also cover start held through reset and release of the Pmod pins when the chip is deselected.
- The bench plays an external test song, built-in Steve and a packed demo in succession, without resetting between sources. It measures the opening pitches of both external demos and checks the recorded SPI addresses. Changing song or speed switches after a cue must leave the current playback intact.

Gate-level simulation covers the opening E4 and reset at both speeds, and packs the pickup test at 6000 BPM for a 40 ms bar. This keeps the full 384 million cycles of Steve playback and WAV export in RTL simulation. Both runs check the same mixed-record transitions, PWM streams, score timing vectors and flash interface.

To inspect the pins, open `gtkwave tb.fst tb.gtkw` from `test/`. The trace includes both Pmod directions and output enables. For the gate-level run, put the hardened functional netlist in `test/gate_level_netlist.v`, set `PDK_ROOT` to the directory containing `gf180mcuD/`, and run:

```sh
make -B SIM=icarus GATES=yes
python -m cocotb_tools.check_results results.xml
```
