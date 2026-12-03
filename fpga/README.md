# Play Steve and the song library on an Arty A7

The Arty bitstream includes the original eight bars of *Le Poisson Steve* in slot 0. Plug the MuseLab speaker into **JA**, select slot 0, and cue the song with **JD empty**. Choose either the **100T onboard flash** build below for 48 songs with JD free or the **JD Pmod** build for 63 songs. The Arty uses the same fixed 16 MHz player as the ASIC. Its MMCM derives an 80 MHz fabric clock from the 100 MHz oscillator. One enable every five fabric cycles gives the player a tick every 62.5 ns. The player advances melody timers every 16 ticks and PWM timers every tick.

Scores from the 79/159 revision work unchanged. Re-encode older clips for 0–100% PWM with silence at 50%. Repack earlier millisecond-format scores before using the new bitstream. The onboard build script packs text scores. For a PWM clip on JD, use the [recorded audio instructions](../README.md#play-recorded-audio-at-16-mhz) and program the compact file at the printed offset. Cue its first slot with S2 ON for the default 200 kHz file or OFF for a 100 kHz file built with `--normal`. With board controls, BTN2 takes the place of S2. The digit pattern stays on A during PWM playback.

## Arty A7-100T onboard flash

Connect the [three MuseLab Pmods](#connect-the-pmods) with power off. Leave JD empty. For a first test over USB-JTAG, use the [100T MuseLab JD build](#build-and-cue-a-song-with-the-jd-profile) and select slot 0. The FPGA forgets a JTAG-loaded design when power is removed.

For standalone operation, run the following command from the repository root with Vivado and Python 3 on PATH. On Windows you can use the Vivado command prompt or invoke `vivado.bat` by its full path in PowerShell.

```sh
vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab onboard
```

The build creates `build/arty-flash-100T-muselab-onboard/arty-100T.mcs`. It combines the boot bitstream at address zero with the 12 MiB song payload at `0x400000`. The build stops before programming. The separate `.bit` can run Steve over JTAG and read a library already programmed on the board.

Review `timing.rpt`, `utilization.rpt` and `drc.rpt` in the build directory. Vivado 2025.2 reports RPBF-3 on the four bidirectional QSPI pins because this design uses fixed directions. Only DQ1 (MISO) receives data. DQ0 drives MOSI and DQ2 and DQ3 stay high. The JD build uses fixed directions on all eight JD contacts.

The build checks the Intel HEX checksums, the bitstream bytes, the slot addresses and the erased space across the full 16 MiB image. To repeat the check for the demo songs, run the following command. For a custom library, append the same score paths and gaps you used for the build.

```sh
python fpga/verify_mcs.py build/arty-flash-100T-muselab-onboard
```

**Programming the MCS replaces the board's existing boot image and song data.** Save anything you need first.

1. Connect the Arty over USB-JTAG. In Vivado Hardware Manager, open the target, right-click the FPGA and select **Add Configuration Memory Device**. Match the 128 Mbit SPI flash fitted at IC4. For the tested S25FL128SAG, select `s25fl128sxxxxxx0-spi-x1_x2_x4` in Vivado 2025.2. [Digilent flash variants](https://files.digilent.com/resources/programmable-logic/documents/S25FL127S_PCN.pdf)
2. Back up the entire device before erasing it. With the indirect programming bitstream loaded, use `readback_hw_cfgmem -format bin -all -file original-flash.bin [current_hw_cfgmem]` in the Vivado Tcl console. Check that the file is 16,777,216 bytes and keep it outside the build directory.
3. Choose **Program Configuration Memory Device**. Select the combined `arty-100T.mcs`, enable erase, blank check, program and verify, and choose the entire device range. Keep power connected through verification. The standalone `songs.bin` belongs at offset `0x400000`. Writing it at zero would overwrite the boot image.
4. For an independent check, repeat the readback command with a new filename, `programmed.bin`. From the repository root, run `python fpga/verify_mcs.py --readback programmed.bin build/arty-flash-100T-muselab-onboard` with the actual path to that file and any custom score arguments.
5. Power down, fit the JP1 mode jumper for QSPI boot and power up from USB. Wait for the DONE LED. With the DIPs OFF the player starts idle. The MuseLab build takes its cue from JB, so a bare Arty stays quiet even after a successful boot.
6. Leave S1 OFF for at least 10 ms. Set the song and speed switches, then flip S1 ON. Leave it ON after the song finishes to check that playback stops. Flip it OFF and ON to play again. Press BTN1 during playback to stop. Holding S1 ON through reset requires another OFF–ON transition.

| Slot | S3–S8 switches ON | Demo song or slot use | S2 OFF | S2 ON |
| --- | --- | --- | --- | --- |
| 0 | None | Le Poisson Steve, on chip | 16 s | 8 s |
| 1–15 | S3 for 1, S3–S6 for 15 | Reserved for configuration | Silent | Silent |
| 16 | S7 | Harbor Lights at `0x400000` | 8 s | 4 s |
| 17 | S7 and S3 | Bubble Trail at `0x440000` | 4 s | 2 s |
| 18–63 | S7 and S4 for 18 | Empty in the demo image | Silent | Silent |

Steve opens on E4 (about 329.6 Hz) at either speed. D0, D3, D4, D5 and D6 light for E. D7 follows the audio and may appear dimmer. Check the sustained D4 across bars four and five, then switch between the flash songs and Steve with S1 OFF between cues.

To replace the demos, append up to 48 score paths to the Vivado command, starting at slot 16. Use `-` for an empty slot. For example, appending `score/bubble_trail.txt - score/harbor_lights.txt` puts songs in slots 16 and 18. The same build also accepts `dip` in place of `muselab` for standard Pmod wiring.

The FPGA wrapper holds flash select high through four clock cycles after startup so STARTUPE2 can take control of CCLK. It then uses the same 8 MHz SPI reader as the JD build. [Digilent constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc) · [AMD configuration guide](https://docs.amd.com/v/u/en-US/ug470_7Series_Config)

## Prepare the JD Pmod library

From the repository root, run:

```sh
python3 score/pack.py -o build/songs.bin
```

The demo image reserves slot 0 and places Harbor Lights in slot 1 and Bubble Trail in slot 2. Program the Pmod's NOR flash at offset zero before installing it on the Arty. The Tiny Tapeout demo board supports this through the WebSerial flasher and its BIDIR header. Select the chip ROM project before flashing. The Arty reads the flash when you cue an external song. [Tiny Tapeout flash configuration guide](https://tinytapeout.com/guides/configure-flash-qspi-pmod/)

## Connect the Pmods

With power off, align the GND and 3V3 contacts at the same end of each header. The Arty bitstream, including Steve, goes in the FPGA over USB-JTAG.

| Arty header | Module | Connections |
| --- | --- | --- |
| JA | MuseLab PMOD-AUDIO v1.2 | Physical JA7 (D13) drives the onboard speaker. Start with low volume. |
| JB | Optional MuseLab PMOD-SWITCH v1.0 | S1–S4 use JB7–JB10. S5–S8 use JB1–JB4. ON reads high. |
| JC | Optional MuseLab PMOD-LED v1.1 | D0–D3 use JC7–JC10. D4–D7 use JC1–JC4. Each LED lights when its pin is low. |
| JD | Optional Tiny Tapeout QSPI Pmod for songs 1–63 | JD1 flash CS#, JD2 MOSI, JD3 MISO, JD4 SCLK. JD7–JD8 hold IO2/IO3 high. JD9–JD10 deselect both PSRAM chips. |

The reader sends the standard single-lane `03h` flash command at 8 MHz. [QSPI Pmod pinout](https://github.com/mole99/qspi-pmod#pinout) · [MuseLab module schematics](https://github.com/wuxx/icesugar/tree/master/schematic) · [Arty A7-35T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc) · [Arty A7-100T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc)

## Build and cue a song with the JD profile

Read the 35T or 100T marking on the board. For the MuseLab switch and LED modules shown above, run one of these commands in a Vivado-enabled shell from the repository root:

```sh
vivado -mode batch -source fpga/build.tcl -tclargs 35T muselab
vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab
```

Program the matching `build/arty-flash-35T-muselab/arty-35T.bit` or `build/arty-flash-100T-muselab/arty-100T.bit` in Vivado Hardware Manager.

| Build option | Cue | Speed at cue | Song selection |
| --- | --- | --- | --- |
| `muselab` | S1 rising | S2 ON doubles speed | S3–S8 have weights 1, 2, 4, 8, 16, 32 |
| `dip` | First external switch rising | Second external switch ON doubles speed | Remaining six switches have the same weights. This build uses standard pin order on JB and active-high LEDs on JC. |
| Omit option | BTN0 | Hold BTN2 while cueing for double speed | SW0–SW3 have weights 1, 2, 4, 8 for slots 0–15. JC drives active-high LEDs. |

With all MuseLab switches OFF, tap BTN1 (reset). Leave S1 OFF for at least 10 ms and then flip it ON. You should hear Steve open on E4. D0, D3, D4, D5 and D6 show the E segment pattern, and D7 follows the audio. The complete built-in phrase lasts 16 seconds. With a programmed Pmod on JD, return S1 to OFF, turn on S3 and, after the first song ends, flip S1 ON again to hear song 1. S4 alone selects song 2. Reprogram the flash to change these external songs.

Slot and speed are latched when the cue is accepted. BTN1 aborts playback in all three builds. Rests and erased external slots leave the speaker and note display quiet. Allow roughly 10 ms for the start control to debounce.

## Run the pin tests

The Icarus tests model the MMCM output and lock delay. Both Arty XDC profiles exclude the MISO input path from static timing analysis. Check flash operation on hardware as well as fabric timing. The ASIC uses a direct MISO sample without the Arty wrapper’s two extra synchronizer stages. Use the Vivado build reports for routed timing and the physical board for a listening test.

```sh
mkdir -p build
iverilog -g2012 -s test_arty_pmods -o build/test_arty_pmods fpga/test_arty_pmods.v fpga/arty_top.v src/flash_player.v src/steve_rom.v
vvp build/test_arty_pmods
```

For each build option, the test leaves JD unplugged, cues Steve and measures its opening pitch on JA7, its display on JC and all eight idle levels on JD. It then attaches a flash model, selects an external song and checks its read command, address, pitch and duration. A PWM frame follows the E4 in the same SPI transaction. The test measures its high time and total length at 100 or 200 kHz.

Run the onboard test separately. Its simulation-only STARTUPE2 model delays EOS and absorbs the initial three CCLK cycles. The test also checks that slot 15 stays quiet, changing the selector with S1 held cannot start playback, and slot 16 sends a read to 0x400000 and produces the expected audio.

```sh
mkdir -p build
iverilog -g2012 -DARTY_ONBOARD_FLASH -s test_arty_onboard -o build/test_arty_onboard fpga/test_arty_onboard.v fpga/test_arty_pmods.v fpga/arty_top.v src/flash_player.v src/steve_rom.v
vvp build/test_arty_onboard
```
