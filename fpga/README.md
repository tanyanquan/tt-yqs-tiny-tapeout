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

1. Power and program the board. Release BTN0 for at least 10 ms. BTN1 resets playback at any time.
2. Set SW0 low for 120 BPM or high for double speed before the cue.
3. Start the laptop backing track and choose the downbeat for bar 1. The first E4 sounds about 10 ms after BTN0 becomes stable, so press the button just ahead of that downbeat. Hold it for at least 10 ms. The eight bars play once in 16 seconds, or 8 seconds at double speed. Release BTN0 for at least 10 ms before pressing again.

The 100 MHz oscillator clocks all registers. A one-cycle enable every 100 cycles advances the same score and player used in the ASIC at 1 MHz. The wrapper synchronizes all three controls and debounces both press and release on BTN0.

| Board signal | FPGA package pin | Function |
| --- | --- | --- |
| Oscillator | E3 | 100 MHz |
| BTN0 | D9 | Start |
| BTN1 | C9 | Reset, active high |
| SW0 | A8 | Double speed |
| JA1 (`ja[0]`) | G13 | Mono square wave |

Pin mappings follow Digilent's master constraints for revisions D and E. [35T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc) · [100T constraints](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc)
