# Simulate built-in Steve and the SPI song library

From the repository root, run the following with Python 3.11, GNU Make and Icarus Verilog installed.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r test/requirements.txt
cd test
make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

The tests exercise the chip through its Tiny Tapeout pins. Slot 0 plays all eight bars from the on-chip ROM with MISO floating at normal speed. It plays again at double speed with a different score deliberately stored at flash address zero. Both runs measure every sounding pitch, check letters and rests against `score/lead.txt`, verify the sustained D4 that crosses a bar line, and watch for any change on flash CS or SCK. The phrase lasts 16 seconds at normal speed and 8 seconds at double speed.

For the external slots, the testbench supplies a mode-0 SPI NOR model. It samples MOSI on rising SCK, drives MISO after falling SCK, decodes a 03h command with a 24-bit address, and returns sequential bytes. Unprogrammed bytes read as FFh. The tests check both PSRAM chip selects, /WP, /HOLD and the MISO output-enable mask while flash is selected.

- A hand-encoded song in slot 63 checks address FC0000h, note pitch, note and rest durations at both speeds, and replay after releasing the cue.
- Empty, erased and invalid records end playback. Reset is exercised midway through an address and during a sounding note. The tests also cover start held through reset and release of the Pmod pins when the chip is deselected.
- The bench plays an external test song, built-in Steve and a packed demo in succession, without resetting between sources. It measures the opening pitches of both external demos and checks the recorded SPI addresses. Changing song or speed switches after a cue must leave the current playback intact.

To inspect the pins, open `gtkwave tb.fst tb.gtkw` from `test/`. The trace includes both Pmod directions and output enables. For the gate-level run, put the hardened functional netlist in `test/gate_level_netlist.v`, set `PDK_ROOT` to the directory containing `gf180mcuD/`, and run:

```sh
make -B SIM=icarus GATES=yes
python -m cocotb_tools.check_results results.xml
```
