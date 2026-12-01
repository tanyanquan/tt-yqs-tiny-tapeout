# Hear the eight bars on an Arty A7

## Build and program

Read the 35T or 100T marking on the board. In a Vivado-enabled shell, run the corresponding command from the repository root.

| Arty A7 | Vivado part | Command |
| --- | --- | --- |
| 35T | `xc7a35ticsg324-1L` | `vivado -mode batch -source fpga/build.tcl -tclargs 35T` |
| 100T | `xc7a100tcsg324-1` | `vivado -mode batch -source fpga/build.tcl -tclargs 100T` |

The script writes the bitstream, routed timing summary and utilization report into `build/arty-35T/` or `build/arty-100T/`. Connect the board's USB-JTAG port. In Vivado Hardware Manager, open the target, select **Program Device** and choose the matching `.bit` file.

## Wire and cue

With the board powered off, jumper Arty JA1 to J1 pin 1 (`IL`) on the MuseLab PMOD-AUDIO v1.2. Connect Arty GND to module J1 pin 5 and 3V3 to J1 pin 6. Attach a suitable speaker across the module's J2 output pair (`OUTL_P`, `OUTL_N`). The module's 3.5 mm jack is an input. [MuseLab v1.2 schematic](https://github.com/wuxx/icesugar/blob/master/schematic/pmod-audio-v1.2.pdf)

1. Power and program the board. Release the buttons for at least 10 ms. The chip starts in the original key. BTN1 resets playback and clears the stored transposition.
2. To change key, set SW3 through SW0 to the number of semitones in binary (weights 8, 4, 2, 1). Press BTN2 to store an upward shift or BTN3 for a downward shift. The range is 0–12 in either direction. Codes 13–15 select 12. For example, set `0111` and press BTN2 for a perfect fifth up. Hold each press and release for at least 10 ms.
3. After storing the pitch, set SW0 low for 120 BPM or high for double speed. Set SW1 low to show the current note letter or high to show the transposition magnitude, including while idle. The magnitude display uses A, b and C for 10, 11 and 12. SW1 changes the display immediately. Restore it to your preferred mode after each pitch entry. Moving these switches leaves the stored pitch intact.
4. Start the backing track and cue BTN0 about 10 ms ahead of the downbeat to allow for debounce. At the original pitch you will hear E4. With seven semitones up you will hear B4. The phrase plays once in 16 seconds or 8 seconds at double speed. You can store a new pitch while playing. It takes effect when the next note begins.

The Arty A7 has no onboard seven-segment digit. For an optional common-cathode digit, connect JA2, JA3, JA4, JA7, JA8, JA9 and JA10 through individual current-limiting resistors to segments A through G, respectively, and connect the common cathode to ground. The display signals are active high. JA1 remains the audio output.

The 100 MHz oscillator clocks all registers. A one-cycle enable every 100 cycles advances the same score and player used in the ASIC at 1 MHz. All buttons and switches pass through two-stage synchronizers. The start and pitch buttons each have their own debounce counter.

| Board signal | FPGA package pin | Function |
| --- | --- | --- |
| Oscillator | E3 | 100 MHz |
| BTN0 | D9 | Start |
| BTN1 | C9 | Reset, active high |
| BTN2, BTN3 | B9, B8 | Store upward or downward transposition |
| SW0–SW3 | A8, C11, C10, A10 | Transposition magnitude when stored. SW0 selects speed at start and SW1 selects the live display mode. |
| JA1 (`ja[0]`) | G13 | Mono square wave |
| JA2, JA3, JA4, JA7, JA8, JA9, JA10 | B11, A11, D12, D13, B18, A18, K16 | Segments A through G |

Pin mappings follow Digilent's master constraints for revisions D and E. [35T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc) · [100T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc)
