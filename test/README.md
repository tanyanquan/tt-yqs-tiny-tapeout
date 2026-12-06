# Simulate the 16 MHz player

Run the commands below from the repository root in a POSIX shell. Install Python 3.11 with `venv`, GNU Make and Icarus Verilog (`iverilog` and `vvp`). RTL simulation needs no PDK or physical flash.

## Run the full regression

```sh
python3.11 -m venv build/venv
. build/venv/bin/activate
python -m pip install -r test/requirements.txt
python score/generate_steve_rom.py --check
make -C test -B SIM=icarus
python -m cocotb_tools.check_results test/results.xml
```

The regression runs cocotb tests through the Tiny Tapeout pins and Python tests covering the encoders, diagnostic image and jukebox. Allow several minutes for the two complete Steve playbacks, which alone simulate about 508 million clock cycles. The [test workflow](../.github/workflows/test.yaml) also builds the demo scores. Its `test-results` artifact contains the WAV, FST trace and XML report. The separate `qspi-song-library` artifact contains the flash image.

## Listen to Steve

The full run generates `test/output/eight-bars.wav`. After setup, the following commands regenerate it using only the normal-speed cocotb case.

```sh
make -C test -B SIM=icarus COCOTB_TEST_FILTER=builtin_steve_without_flash
python -m cocotb_tools.check_results test/results.xml
```

The WAV starts on E4 and contains the 16-second square-wave melody followed by a 5.18096-second rest. The test timestamps transitions on `uo_out[7]` from the first event and holds each level until the next edge. It writes 1,016,686 unsigned 8-bit mono samples at 48 kHz, with 128 for low and 192 for high. This captures the digital pin before the Audio Pmod's analog filter. The WAV sample rate is independent of the PWM carrier used for recorded clips.

## Check PWM and SPI quickly

Run the three PWM cases separately to avoid replaying the entire song. Each invocation replaces `test/results.xml` and `test/tb.fst`.

```sh
make -C test -B SIM=icarus COCOTB_TEST_FILTER=pwm_stream_at_16mhz
make -C test -B SIM=icarus COCOTB_TEST_FILTER=mixed_records_at_16mhz
make -C test -B SIM=icarus COCOTB_TEST_FILTER=display_at_16mhz
```

Every RTL invocation also checks the score and PWM encoders. Run those tests alone with `python -m unittest discover -s score -v`. To inspect the most recent pin trace, run `(cd test && gtkwave tb.fst tb.gtkw)`. The trace includes the input, output and bidirectional buses, output enables and reset. The free-running clock is omitted to keep the file small.

## Check a recording across slots 62 and 63

This RTL test needs only Python 3.11 and Icarus Verilog. Run it separately from the default cocotb and gate-level workflows.

```sh
python test/slot_boundary.py
```

The runner generates a repeatable 44.1 kHz PCM waveform, encodes it with the production 200 kHz encoder and starts a single SPI read at `0xF80000`. CI repeats the entire stream with MISO delayed by 1, 35 and 120 ns after falling SCK. The last case exercises capture beyond the rising edge. The test checks the audio pin and the encoded spinner against its 100 ms step schedule for all 5,260,800 clocks of the 65,760 frames, including 224 frames beyond the slot boundary at `0xFC0000`. It also checks output enables, chip selects, the read length and return to idle after releasing start. Temporary files are removed after the run.

## What the RTL tests verify

The testbench drives one 16 MHz project clock. A simulated mode-0 SPI NOR accepts an 8 MHz `0x03` read, a 24-bit byte address and sequential transfers. Erased bytes read as `0xFF`. The model checks the flash control pins, both PSRAM selects and the MISO output-enable mask.

| Cocotb test | Expected behavior |
| --- | --- |
| `builtin_steve_without_flash` | Slot 0 plays all eight bars with MISO floating and the flash bus idle. Pitch, rests, note letters and timing match [the written score](../score/lead.txt). D4 stays in phase across bars 4–5. Releasing S1 through the internal rests and raising it again during the last E4 repeats the opening E4 after the closing rest, two clocks after the 21.18096-second pass. |
| `flash_to_builtin_and_back` | Slot 0 plays for 8 seconds at double tempo, ignoring a different word at flash address zero. Release 100 ms into the closing rest, inject three 200 µs bounces and another after 10 ms of low, then verify silence and a fresh flash cue after 10.25 ms of stable low. Both external demos start on the expected pitch and letter. |
| `exact_boundaries_and_recue` | Slot 63 starts at `0xFC0000`. Note and rest lengths halve at double tempo without pitch changes. Lowering S1 allows one pass. Switch changes leave the current pass unchanged. |
| `held_start_loops_and_resamples` | Held S1 repeats slot 10, then switches to slot 11 at 200 kHz on the next pass. Each repeat issues a fresh read. Releasing S1 mid-clip lets it finish and return to idle. |
| `flashed_pickup_and_enharmonic_notes` | The packed RTL example starts with a 124.96 ms rest. Db4 and C#4 share a 1,804 µs half-period and display `d` and `C` respectively. |
| `pwm_stream_at_16mhz` | A continuous read with 35 ns simulated MISO delay after falling SCK covers widths 1–79 at 200 kHz and 1–159 at 100 kHz. Each pulse and the final stop are timed at the pins. |
| `display_at_16mhz` | All 128 segment masks at both speeds with transitions between scores and PWM, including blank with sound and lit with zero width. |
| `mixed_records_at_16mhz` | Notes, rests and PWM share one transaction. Repeated 0% and 100% frames, one-clock pulses and the reserved bit exercise the decoder. A zero-width PWM frame continues playback. |
| `erased_invalid_and_reset` | Empty slots, erased words and malformed notes stop playback without retrying while S1 is high. Reset silences the chip mid-address and mid-note. Start held through reset needs a new edge. Deselecting the project releases the bidirectional drivers. |
| `aquarium_with_external_note` | `0xA8` keeps audio on OUTPUT 7 while reading slot 42. Reset with switches off restores the digit and the opening E of slot 0. |
| `aquarium_stacked_audio` | `0xAA` routes audio to BIDIR 7. The model pulls the downstream RAM B select high. Slot 42 plays at normal speed with S2 cleared after reset. |
| `aquarium_silent_direct_flash` | `0xAC` reads slot 43 directly with both RAM selects high. Changing switches to `0xAA` during playback leaves both LCD reset outputs silent. Reset with `0xAE` selects the digit. |

Run the three wiring tests with `make -C test -B SIM=icarus COCOTB_TEST_FILTER=aquarium`. They check pins during the LCD startup delay. The [separate display simulation](../fpga/AQUARIUM.md) checks the SPI commands and rendered pixels.

These simulated pin delays do not establish the board's timing margin. The [Arty tests](../fpga/README.md#run-the-pin-tests) cover the separate FPGA wrapper and its MISO synchronizer.

## Run the gate-level regression

The [GDS workflow](../.github/workflows/gds.yaml) supplies the hardened netlist and GF180 models automatically in the `gl_test` job. To reproduce it locally, extract the matching commit's `tt_submission` artifact under `build/gds/` so that `build/gds/tt_submission/pdk.json` exists. Install the indicated open_pdks revision and replace the example path below with the parent directory of `gf180mcuD/`.

```sh
export PDK_ROOT=/path/to/pdks
cp build/gds/tt_submission/tt_um_tanyanquan_le_poisson_steve.v test/gate_level_netlist.v
make -C test -B SIM=icarus GATES=yes
python -m cocotb_tools.check_results test/results.xml
```

The gate-level run checks Steve's opening E4 and reset at both speeds. It shortens the pickup test to a 40 ms bar at 6,000 BPM and retains the PWM sweeps, mixed records and SPI checks. Full-song playback and WAV export run only at RTL. The gate-level Makefile uses functional cell models. For routed setup and hold margins, inspect `tt_submission/stats/metrics.csv` from the same build.

[Formal verification](../formal/README.md) covers ASIC properties and RTL-to-routed-netlist equivalence.
