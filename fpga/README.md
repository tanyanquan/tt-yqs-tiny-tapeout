# Play Steve on an Arty A7

The [aquarium build](AQUARIUM.md) runs on the A7-100T with a MuseLab 0.96-inch ST7735S plugged directly into JD. It always displays Steve. Select the tune with the JB switches after reset. The Tiny Tapeout mode patterns apply to the ASIC wrapper.

The FPGA runs the [same player and score ROM as the ASIC](../src/). Slot 0 always plays the eight-bar melody without reading flash. Choose a build based on where you want to store additional songs.

| Build | Board | Flash source | External slots |
| --- | --- | --- | --- |
| JD | A7-35T or A7-100T | Tiny Tapeout QSPI Pmod on JD | 1–63 with external switches, 1–15 with board controls |
| Onboard | A7-100T | 16 MiB configuration flash | 16–63 with external switches |
| Aquarium | A7-100T | Onboard flash, LCD on JD | 16–63 with MuseLab switches |

## Connect the Pmods

Disconnect power before fitting modules. Align 3V3 and GND on each header and start with the speaker volume low.

| Header | Module | Wiring for the `muselab` build |
| --- | --- | --- |
| JA | MuseLab PMOD-AUDIO v1.2 | Physical **JA7** (`ja[4]`, package D13) drives the speaker. |
| JB | MuseLab PMOD-SWITCH v1.0 | S1–S4 use JB7–JB10. S5–S8 use JB1–JB4. ON reads high. |
| JC | Optional MuseLab PMOD-LED v1.1 | D0–D3 use JC7–JC10. D4–D7 use JC1–JC4. The LEDs are active low. |
| JD | Optional Tiny Tapeout QSPI Pmod | JD1–JD4 carry CS#, MOSI, MISO and SCLK. JD7–JD8 hold IO2 and IO3 high. JD9–JD10 deselect both PSRAMs. Leave JD empty for the standard onboard build. |
| JD | MuseLab ST7735S, aquarium build only | Use both rows. JD1–JD4 drive CS#, MOSI, D/C and SCK. JD9 and JD10 both drive RESET#. |

The `muselab` build needs the switch module on JB to start playback. For a bare Arty with an audio output, use the board-control build below. [MuseLab schematics](https://github.com/wuxx/icesugar/tree/master/schematic) · [QSPI Pmod pinout](https://github.com/mole99/qspi-pmod#pinout) · [Digilent 35T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc) · [100T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc)

## Try it over JTAG

1. Check the 35T or 100T marking. Run **one** matching command from the repository root in a Vivado shell. The onboard build also needs Python 3 on PATH. The commands build files only.
2. Connect USB and open **Vivado → Hardware Manager → Open Target → Auto Connect**. Check that the FPGA part matches the board. Right-click the FPGA, choose **Program Device**, select the generated `.bit` and click **Program**. Wait for DONE.
3. Turn all MuseLab switches OFF, tap **BTN1** to reset and leave S1 OFF for at least 10 ms. Flip **S1 ON**. Steve opens on E4 (about 329.6 Hz). D0, D3, D4, D5 and D6 light for E. D7 follows the audio. The tied D4 continues across bars 4 and 5.
4. Leave S1 ON and listen for the opening E4 again after 21.18096 seconds (16 seconds of melody plus a 5.18096-second rest). Turn S1 OFF during the repeated melody to skip its closing rest, or during the rest to end it as soon as the release registers. For one fast pass, set S2 ON, raise S1 and lower it again. Steve plays for 8 seconds at the same pitch. Holding S1 would add a 2.59048-second rest before repeating. BTN1 stops playback. If S1 stays ON through reset, switch it OFF and ON again to restart.

| Profile | Build command | Generated bitstream |
| --- | --- | --- |
| 100T aquarium, MuseLab | `vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab aquarium` | `build/arty-flash-100T-muselab-st7735/arty-100T.bit` |
| 100T onboard, MuseLab | `vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab onboard` | `build/arty-flash-100T-muselab-onboard/arty-100T.bit` |
| 100T JD, MuseLab | `vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab` | `build/arty-flash-100T-muselab/arty-100T.bit` |
| 35T JD, MuseLab | `vivado -mode batch -source fpga/build.tcl -tclargs 35T muselab` | `build/arty-flash-35T-muselab/arty-35T.bit` |
| 100T JD, board controls | `vivado -mode batch -source fpga/build.tcl -tclargs 100T` | `build/arty-flash-100T/arty-100T.bit` |

For 35T board controls replace `100T` with `35T` in the last row. **JTAG programming is temporary.** It leaves flash unchanged, including any older scores. Power cycling reloads the existing boot image when JP1 selects QSPI boot.

### Controls

- **MuseLab** uses S1 to start, S2 for speed and S3–S8 for slot selection. Add the weights **1, 2, 4, 8, 16, 32** of the switches that are ON. Only BTN1 is used on the Arty itself.
- **Board controls** use BTN0 to start, BTN2 held at the cue for fast timing and SW0–SW3 with weights 1, 2, 4, 8. JC is active high.
- **Standard external switches** use `dip` in place of `muselab`. JB follows physical contact order 1, 2, 3, 4, 7, 8, 9, 10. The first two bits are start and speed. JC is active high.

Hold S1 or BTN0 to loop. Allow 10 ms for each press and release to register. Release at least 10 ms before the end to avoid starting another pass. The player samples speed and slot at the start of every pass. For recorded audio, match S2 to the encoding of the clip.

## Arty A7-100T onboard flash

The first 4 MiB are reserved for FPGA configuration. The wrapper redirects slot 0 to ROM and rejects cues for slots 1–15. Selecting a reserved slot while S1 is ON cancels further repeats, even if you switch back. The current pass finishes. Turn S1 OFF before cueing a playable slot again. Slots 16–63 each start at a 256 KiB boundary.

| Slot | Address switches ON | Default combined image | S2 OFF | S2 ON |
| --- | --- | --- | --- | --- |
| 0 | None | Steve in ROM, S1 held | 21.18096 s | 10.59048 s |
| 1–15 | S3 for slot 1 | Reserved | Silent | Silent |
| 16 | S7 | Harbor Lights at `0x400000` | 8 s | 4 s |
| 17 | S3 + S7 | Bubble Trail at `0x440000` | 4 s | 2 s |
| 18–63 | S4 + S7 for slot 18 | Erased | Silent | Silent |

**Older flash scores** used millisecond durations. This player reads those values as 160 µs units at normal speed, so the older demos last 1.28 s and 0.64 s. Repack from the original score files for the durations above. Scores packed in 160 µs units already match the player.

### Recorded audio in slot 18

The separate 15-second listening test used a 44.1 kHz mono WAV and a **200 kHz** PWM stream. The recording is absent from the repository and the default image. To prepare your own clip, use an integer PCM WAV and run this command from the repository root.

```sh
python score/encode_pwm.py clip.wav --slot 18 -o build/clip.bin
```

In the Vivado Tcl console, with the repository root as the working directory, create a data-only MCS.

```tcl
write_cfgmem -format mcs -size 16 -interface SPIx1 -loaddata [list up 0x480000 [file normalize build/clip.bin]] [file normalize build/clip.mcs]
```

A 15-second clip occupies 12,000,004 bytes from `0x480000` through `0xFF1B03`, including the stop word. Check the range in the generated `.prm` file. Follow steps 1–2 of [flash backup](#standalone-boot-and-flash-backup), then choose **Program Configuration Memory Device** with `clip.mcs`. Select **only the configuration file address range** (`use_file`) and enable erase, blank check, program and verify. This replaces the previous recording across slots 18–63. Check that the final erase sector contains no unrelated data after the clip. Compare a fresh readback with the backup outside the updated region and with `clip.bin` inside it.

Reload the onboard `.bit` over JTAG. With S1 OFF, turn on **S2, S4 and S7** only, then raise S1. The default clip shows A. With this new bitstream, add `--display linear`, `mouth`, `vu`, `spinner` or `blank` to the encoder command to animate D0–D6 (segments A–G). The linear meter starts beside the audio indicator D7 and fills from D6 toward D0 as the peak rises. Silence lets it decay to zero, one LED every 20 ms. D7 still follows audio. Selecting a later occupied slot starts partway through the recording. The flash reader continues across slot boundaries until the stop word.

For experimental 100 kHz playback, encode a separate file with `--normal` and leave S2 OFF. Both rates use 8 MHz SPI. Switching S2 alone changes the frame length and playback speed. Re-encode older 50–100% clips to use the full 0–100% range, with silence at 50%.

### Standalone boot and flash backup

The onboard build produces `arty-100T.mcs` beside the bitstream. It combines FPGA configuration at address zero with a 12 MiB `songs.bin` at `0x400000`. The build checks the image against the configuration bytes, packed songs and erased padding. To change the library, append up to 48 text score paths to the build command, starting at slot 16. Use `-` for gaps.

**Programming the full combined MCS replaces the boot image and every song, including any custom PWM clip.** For a temporary player change, use JTAG alone.

1. Open the USB-JTAG target. In Hardware Manager, right-click the FPGA and select **Add Configuration Memory Device**. Match the flash marking. For the tested S25FL128SAG on the 100T, choose `s25fl128sxxxxxx0-spi-x1_x2_x4` in Vivado 2025.2. [Digilent flash variants](https://files.digilent.com/resources/programmable-logic/documents/S25FL127S_PCN.pdf)
2. With the indirect flash access bitstream loaded, run `readback_hw_cfgmem -format bin -all -file original-flash.bin [get_property PROGRAM.HW_CFGMEM [current_hw_device]]` in the Vivado Tcl console. Check for exactly 16,777,216 bytes and keep the backup outside the build directory.
3. For a complete standalone installation choose **Program Configuration Memory Device** with `arty-100T.mcs`. Select the entire device and enable erase, blank check, program and verify. Keep power connected. A data-only update uses the file range described above.
4. Repeat the readback with a fresh filename, `programmed.bin`. To verify a complete combined image, run the command below, adding the same score arguments used for the build. This check expects the original score image and erased padding. It will flag a separately added PWM clip as a difference.
5. Power down, fit JP1 for QSPI boot, reconnect USB and wait for DONE. Cue Steve with the same switches used for JTAG.

```sh
python fpga/verify_mcs.py --readback programmed.bin build/arty-flash-100T-muselab-onboard
```

## Prepare the JD Pmod library

Run `python score/pack.py -o build/songs.bin` from the repository root. Program and verify this **external Pmod image at offset zero** using the [Tiny Tapeout flash guide](https://tinytapeout.com/guides/configure-flash-qspi-pmod/). Fit the Pmod on JD with power off. With the JD build, S3 selects Harbor Lights in slot 1 and S4 selects Bubble Trail in slot 2. For recorded audio, use the [PWM encoder](../score/encode_pwm.py) and the printed starting offset. With all six address switches, JD accepts external slots 1–63.

## Run the pin tests

Run from the repository root with Icarus Verilog installed.

```sh
mkdir -p build
iverilog -g2012 -s test_arty_pmods -o build/test_arty_pmods fpga/test_arty_pmods.v fpga/arty_top.v src/flash_player.v src/steve_rom.v
vvp build/test_arty_pmods
iverilog -g2012 -DARTY_ONBOARD_FLASH -s test_arty_onboard -o build/test_arty_onboard fpga/test_arty_onboard.v fpga/test_arty_pmods.v fpga/arty_top.v src/flash_player.v src/steve_rom.v
vvp build/test_arty_onboard
```

The JD tests cover all three control profiles, Steve with JD empty, and a flash read that switches from E4 to a short PWM pulse. The onboard test checks CCLK handoff through STARTUPE2, a blocked slot-15 cue and a read from slot 16. These tests model the MMCM and flash. The 100 MHz oscillator feeds an 80 MHz fabric clock, with an enable every five cycles for a 16 MHz player rate. Melody timers advance every 16 enables. PWM timers advance on every enable.

The [direct-JD LCD checks](AQUARIUM.md#startup-and-test-evidence) confirmed swimming and singing on the A7-100T. A temporary build with JD10 held high after configuration also started and recovered after BTN1. The actual Tiny Tapeout Audio Pmod stacks still need a bench test.

The full-range 100T MuseLab onboard build met fabric timing in Vivado 2025.2. A physical Arty test used JTAG and the onboard flash, with the entire flash read back and compared. The 35T board and physical JD QSPI Pmod still need hardware verification. Review `timing.rpt`, `utilization.rpt` and `drc.rpt` in each build directory. Both Arty XDC profiles exclude incoming MISO from static timing analysis. Two 80 MHz synchronizer stages use 25 ns of the 125 ns from falling SCK to the sampling edge. Neither the fabric timing report nor the readback proves error-free streaming through the player. The ASIC samples MISO directly.
