# Hear the eight bars on an Arty A7

## Build and program

Read the 35T or 100T marking on the board. In a Vivado-enabled shell, run the corresponding command from the repository root.

| Arty A7 | Vivado part | Command |
| --- | --- | --- |
| 35T | `xc7a35ticsg324-1L` | `vivado -mode batch -source fpga/build.tcl -tclargs 35T` |
| 100T | `xc7a100tcsg324-1` | `vivado -mode batch -source fpga/build.tcl -tclargs 100T` |

The script writes the bitstream, routed timing summary and utilization report into `build/arty-35T/` or `build/arty-100T/`. Connect the board's USB-JTAG port. In Vivado Hardware Manager, open the target, select **Program Device** and choose the matching `.bit` file.

For an external eight-switch Pmod, append `dip` to either command. The resulting bitstream is under `build/arty-35T-dip/` or `build/arty-100T-dip/`. The default build uses the Arty's onboard switches and buttons.

## Connect the Pmods

Power off before fitting modules. Align the 3V3 and GND contacts at the same end on each header. Plug the MuseLab PMOD-AUDIO v1.2 directly into JA. The FPGA drives **physical JA7** (Digilent bus bit 4, package pin D13) for the module's onboard speaker. Start at low volume. [MuseLab schematic](https://github.com/wuxx/icesugar/blob/master/schematic/pmod-audio-v1.2.pdf)

| Arty header | Module | Signals on physical pins 1, 2, 3, 4, 7, 8, 9, 10 |
| --- | --- | --- |
| JA | MuseLab PMOD-AUDIO v1.2 | JA7 carries mono audio. |
| JB | Optional active-high eight-switch Pmod | Start, double speed, 1, 2, 4, 8 semitones, down, display magnitude |
| JC | Optional active-high eight-LED Pmod | Segments A, B, C, D, E, F, G, then audio |

The JB mapping fits the [iCEBreaker eight-switch Pmod](https://github.com/icebreaker-fpga/icebreaker-pmod/tree/master/dip-switch). On an eight-LED board such as the [Digilent Pmod 8LD](https://digilent.com/reference/_media/reference/pmod/pmod8ld/pmod8ld_rm.pdf), LD0–LD6 show the segment bits individually. LD7 follows the square wave and can glow while a note plays. A seven-segment module needs the same pin order and active-high segment inputs to display letters directly.

## Onboard controls

1. Power and program the board. Release the buttons for at least 10 ms. The chip starts in the original key. BTN1 resets playback and clears the stored transposition.
2. To change key, set SW3 through SW0 to the number of semitones in binary (weights 8, 4, 2, 1). Press BTN2 to store an upward shift or BTN3 for a downward shift. The range is 0–12 in either direction. Codes 13–15 select 12. For example, set `0111` and press BTN2 for a perfect fifth up. Hold each press and release for at least 10 ms.
3. After storing the pitch, set SW0 low for 120 BPM or high for double speed. Set SW1 low to show the current note letter or high to show the transposition magnitude, including while idle. The magnitude display uses A, b and C for 10, 11 and 12. SW1 changes the display immediately. Restore it to your preferred mode after each pitch entry. Moving these switches leaves the stored pitch intact.
4. Start the backing track and cue BTN0 about 10 ms ahead of the downbeat to allow for debounce. At the original pitch you will hear E4. With seven semitones up you will hear B4. The phrase plays once in 16 seconds or 8 seconds at double speed. You can store a new pitch while playing. It takes effect when the next note begins.

## External DIP controls and bench check

With the `dip` build and an active-high JB module, leave all eight switches off, tap BTN1, and allow 10 ms after releasing it. Turn on DIP 8. On a JC Pmod 8LD, LD0–LD5 should light (zero = `0x3f`). Turn on DIP 3 as well. Only LD1 and LD2 should stay on (one = `0x06`). Return DIP 3 and DIP 8 to off. Turn DIP 1 on to play the opening E4 for half a second. The segment bits should read `0x79` and LD7 should follow the audio. At normal speed the phrase ends after 16 seconds. Turn DIP 1 off for at least 10 ms and back on to replay. Keep the switches stable at each note boundary when changing key. BTN1 resets both builds.

To run the FPGA wrapper's pin test from the repository root with Icarus Verilog:

```sh
mkdir -p build
iverilog -g2012 -s test_arty_pmods -o build/test_arty_pmods fpga/test_arty_pmods.v fpga/arty_top.v src/melody_core.v src/melody_score.v
vvp build/test_arty_pmods
```

The 100 MHz oscillator clocks all registers. A one-cycle enable every 100 cycles advances the same score and player used in the ASIC at 1 MHz. All buttons and switches pass through two-stage synchronizers. The start and pitch buttons each have their own debounce counter.

| Board signal | FPGA package pin | Function |
| --- | --- | --- |
| Oscillator | E3 | 100 MHz |
| BTN0 | D9 | Start |
| BTN1 | C9 | Reset, active high |
| BTN2, BTN3 | B9, B8 | Store upward or downward transposition |
| SW0–SW3 | A8, C11, C10, A10 | Transposition magnitude when stored. SW0 selects speed at start and SW1 selects the live display mode. |
| JA7 | D13 | Mono audio |
| JB1–4, JB7–10 | E15, E16, D15, C15, J17, J18, K15, J15 | DIP inputs 0–7 |
| JC1–4, JC7–10 | U12, V12, V10, V11, U14, V14, T13, U13 | Output bits 0–7 |

Pin mappings follow Digilent's master constraints for revisions D and E. [35T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc) · [100T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc)
