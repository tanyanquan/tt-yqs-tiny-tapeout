# Hear the eight bars on an Arty A7

## Build and program

Read the 35T or 100T marking on the board. In a Vivado-enabled shell, run the corresponding command from the repository root.

| Arty A7 | Vivado part | Command |
| --- | --- | --- |
| 35T | `xc7a35ticsg324-1L` | `vivado -mode batch -source fpga/build.tcl -tclargs 35T` |
| 100T | `xc7a100tcsg324-1` | `vivado -mode batch -source fpga/build.tcl -tclargs 100T` |

The script writes the bitstream, routed timing summary and utilization report into `build/arty-35T/` or `build/arty-100T/`. Connect the board's USB-JTAG port. In Vivado Hardware Manager, open the target, select **Program Device** and choose the matching `.bit` file.

For the three MuseLab modules listed below, append `muselab` to the command. For example, `vivado -mode batch -source fpga/build.tcl -tclargs 35T muselab` produces `build/arty-35T-muselab/arty-35T.bit`. Use `100T` for an Arty A7-100T. The `dip` option selects a conventional eight-switch Pmod and active-high LED bank. Omitting the option selects the Arty's onboard switches and buttons with active-high JC outputs.

## Connect the Pmods

Power off before fitting modules. Align the 3V3 and GND contacts at the same end on each header. Plug the MuseLab PMOD-AUDIO v1.2 directly into JA. The FPGA drives **physical JA7** (Digilent bus bit 4, package pin D13) for the module's onboard speaker. Start at low volume. [MuseLab schematic](https://github.com/wuxx/icesugar/blob/master/schematic/pmod-audio-v1.2.pdf)

| Arty header | MuseLab module | Wiring in the `muselab` build |
| --- | --- | --- |
| JA | MuseLab PMOD-AUDIO v1.2 | JA7 carries mono audio. |
| JB | PMOD-SWITCH v1.0 | S1–S4 use JB7–JB10. S5–S8 use JB1–JB4. ON reads high. |
| JC | PMOD-LED v1.1 | D0–D3 use JC7–JC10. D4–D7 use JC1–JC4. Driving a pin low lights its LED. |

On the MuseLab switch bank, S1 starts playback, S2 doubles the tempo, S3–S6 select 1, 2, 4 and 8 semitones, S7 transposes down and S8 previews the magnitude. D0–D6 show segments A–G individually. D7, the leftmost LED in the listing, follows the audio and can glow during a note. [Switch schematic](https://github.com/wuxx/icesugar/blob/master/schematic/pmod-switch-v1.0.pdf) · [LED schematic and layout](https://github.com/wuxx/icesugar/blob/master/schematic/pmod-led-v1.1.pdf) · [Digilent connector drawing, figure 2](https://digilent.com/reference/_media/reference/pmod/pmod-interface-specification-1_2_0.pdf)

The generic `dip` build puts the same functions on physical pins 1–4 then 7–10 for an [iCEBreaker eight-switch Pmod](https://github.com/icebreaker-fpga/icebreaker-pmod/tree/master/dip-switch) and an active-high LED board such as the [Digilent Pmod 8LD](https://digilent.com/reference/_media/reference/pmod/pmod8ld/pmod8ld_rm.pdf).

## Onboard controls

1. Power and program the board. Release the buttons for at least 10 ms. The chip starts in the original key. BTN1 resets playback and clears the stored transposition.
2. To change key, set SW3 through SW0 to the number of semitones in binary (weights 8, 4, 2, 1). Press BTN2 to store an upward shift or BTN3 for a downward shift. The range is 0–12 in either direction. Codes 13–15 select 12. For example, set `0111` and press BTN2 for a perfect fifth up. Hold each press and release for at least 10 ms.
3. After storing the pitch, set SW0 low for 120 BPM or high for double speed. Set SW1 low to show the current note letter or high to show the transposition magnitude, including while idle. The magnitude display uses A, b and C for 10, 11 and 12. SW1 changes the display immediately. Restore it to your preferred mode after each pitch entry. Moving these switches leaves the stored pitch intact.
4. Start the backing track and cue BTN0 about 10 ms ahead of the downbeat to allow for debounce. At the original pitch you will hear E4. With seven semitones up you will hear B4. The phrase plays once in 16 seconds or 8 seconds at double speed. You can store a new pitch while playing. It takes effect when the next note begins.

## External DIP controls and bench check

On the `muselab` build, leave all eight switches off, tap BTN1 and allow 10 ms after releasing it. All LEDs should be dark. Turn on S8. D0–D5 should light, showing the segment pattern for zero. Turn on S3 as well. Only D1 and D2 should stay on, showing one. Return S3 and S8 to off. Flip S1 on to hear the opening E4 for half a second. D0, D3, D4, D5 and D6 show E, and D7 follows the audio. The phrase ends after 16 seconds at normal speed. Turn S1 off for at least 10 ms and back on to replay. BTN1 resets playback in all builds.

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
| JB1–4, JB7–10 | E15, E16, D15, C15, J17, J18, K15, J15 | In `muselab` mode, S5–S8 then S1–S4 |
| JC1–4, JC7–10 | U12, V12, V10, V11, U14, V14, T13, U13 | In `muselab` mode, D4–D7 then D0–D3 |

Pin mappings follow Digilent's master constraints for revisions D and E. [35T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc) · [100T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc)
