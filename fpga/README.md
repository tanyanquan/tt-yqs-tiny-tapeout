# Play Steve and the song library on an Arty A7

The Arty bitstream includes the original eight bars of *Le Poisson Steve* in slot 0. Plug the MuseLab speaker into **JA**, select slot 0, and cue the song with **JD empty**. To add songs in slots 1–63, plug a programmed Tiny Tapeout QSPI Pmod into **JD**. Both song sources use the same player as the ASIC, running from a 1 MHz enable on the Arty's 100 MHz oscillator.

## Prepare the library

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

The reader sends the standard single-lane `03h` flash command at 500 kHz. [QSPI Pmod pinout](https://github.com/mole99/qspi-pmod#pinout) · [MuseLab module schematics](https://github.com/wuxx/icesugar/tree/master/schematic) · [Arty A7-35T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc) · [Arty A7-100T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc)

## Build and cue a song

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

## Run the pin test

```sh
mkdir -p build
iverilog -g2012 -s test_arty_pmods -o build/test_arty_pmods fpga/test_arty_pmods.v fpga/arty_top.v src/flash_player.v src/steve_rom.v
vvp build/test_arty_pmods
```

For each build option, the test leaves JD unplugged, cues Steve and measures its opening pitch on JA7, its display on JC and all eight idle levels on JD. It then attaches a flash model, selects an external song and checks its read command, address, pitch and duration.
