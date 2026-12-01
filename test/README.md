# Simulate the flash-backed melody player

From the repository root, run the following with Python 3.11, GNU Make and Icarus Verilog installed.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r test/requirements.txt
cd test
make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

The testbench connects a software SPI NOR model to the eight Tiny Tapeout bidirectional pins. The model samples MOSI on rising SCK, drives MISO after falling SCK, accepts a 03h command and a 24-bit address, and returns bytes in sequential order. Unprogrammed bytes read as FFh. The tests check both PSRAM chip selects, /WP, /HOLD and the MISO output-enable mask while flash is selected.

The tests exercise three paths:

- A hand-encoded song in slot 63 checks the read address FC0000h, note pitch, exact note and rest durations at both speeds, and replay after releasing the cue. Changing the selection or tempo during a performance must leave it intact.
- Empty, erased and invalid records must end playback. Reset is exercised in the middle of the address and during a sounding note. The test also checks a cue held through reset and the released Pmod pins when the design is deselected.
- The test runs the song packer, plays all eight bars of the resulting Steve image at double speed, checks the digit and rests against `score/lead.txt`, and measures the opening pitch of all three demo songs. The complete Steve phrase lasts eight seconds at double speed.

To inspect the pins, open `gtkwave tb.fst tb.gtkw` from `test/`. The trace includes both Pmod directions and output enables. For the gate-level run, put the hardened functional netlist in `test/gate_level_netlist.v`, set `PDK_ROOT` to the directory containing `gf180mcuD/`, and run:

```sh
make -B SIM=icarus GATES=yes
python -m cocotb_tools.check_results results.xml
```
