## How it works

Song 0 is the complete eight-bar *Le Poisson Steve* lead. An on-chip ROM feeds the player directly, with flash chip-select high and the serial clock low throughout playback. The clock divider, note timer, display and speaker are shared with songs 1–63.

For songs 1–63, the player reads a 16 MiB Winbond flash on the optional Tiny Tapeout QSPI Pmod. It uses the standard single-bit SPI read command (0x03), a 24-bit byte address and a 500 kHz serial clock, derived from the 1 MHz project clock. The flash advances its own address. The chip prefetches each four-byte event while the preceding note plays and pauses the serial clock between fetches. Both PSRAMs stay deselected.

Flash song N starts at byte address N × 262144 for N = 1 through 63. The first 256 KiB are reserved. Old flash images still work because every external song keeps its address. Each slot has room for 65,535 sounding or rest events and one end marker. The packer enforces that limit. The hardware follows the stream until a stop record, so a hand-built image must terminate every used slot.

| Bits in the big-endian 32-bit record | Meaning |
| --- | --- |
| 31–29 | Written note letter, with 0 for rest and 1 through 7 for A through G. For example, B-flat displays `b` and A-sharp displays `A` at the same pitch. |
| 28–16 | Half-period in microseconds at 1 MHz. Sounding notes use 1–8191. A rest is encoded with 0. |
| 15–0 | Duration of 1–65,534 ms at normal speed. A duration of 0 or 65,535 ends playback, including in erased slots. |

The chip displays the letter stored in each event. For example, separately written `Db4` and `C#4` sound alike and display `d` and `C` in turn. A tie keeps the first letter for the whole note. If an older flash image shows a different letter from the one in your score, repack the original score at its original BPM using the packer's `--slot` option. Program and verify the new slot image at the decimal offset the packer prints.

A sounding letter with half-period zero also ends playback. For example, the opening E4 of Steve is four bytes `A5 ED 01 F4`: letter E, 1517 µs per half-cycle and 500 ms duration. Double speed halves the duration and preserves pitch.

## How to test

1. With power off, plug the Tiny Tapeout Audio Pmod into **OUTPUT**. Set its jumper to **Piezo** for the onboard sounder or **Phono** for the 3.5 mm jack. Built-in Steve plays with BIDIR empty.
2. To play the external songs as well, fit the Tiny Tapeout QSPI Pmod directly into **BIDIR**. Program and verify the library at decimal offset 0 following the project README. Disconnect the flasher and return the board to playback mode, for example by cycling power. Leave all eight BIDIR pins as inputs on the demo board's RP2 (`uio_oe_pico = 0`) so the ASIC and flash control the bus. [Flash programming](https://tinytapeout.com/guides/configure-flash-qspi-pmod/) · [Demo-board controls](https://tinytapeout.com/guides/get-started-demoboard-etr/#uio_oe_pico)
3. Select the project and set its clock to 1 MHz. Hold start low, apply active-low reset for at least one rising clock edge, then release reset. Allow the synchronizer to see the low cue before starting.
4. Set `ui_in[7:2]` to a six-bit binary slot number and `ui_in[1]` to the desired speed. Hold them stable before and through the rising start cue on `ui_in[0]`. The chip latches both for this playback. Slot 0 begins on E4, shows E on the digit and plays for 16 seconds, or 8 seconds at double speed.
5. Release start and raise it again after playback to replay. A cue held high through reset must first be released. An end marker silences the speaker and blanks the digit.

## External hardware

| Header | Connection |
| --- | --- |
| BIDIR 0, 1, 2, 3 | Flash chip-select, MOSI, MISO, SPI clock |
| BIDIR 4, 5 | Flash IO2 and IO3 held high |
| BIDIR 6, 7 | PSRAM A and B chip-selects held high |
| Dedicated outputs 0–6 | Seven-segment A through G, active-high |
| Dedicated output 7 | Triangle audio (1-bit PDM) |

On the ETR demo board, OUTPUT J16 pin 10 carries `uo_out[7]` to the Audio Pmod's buffered input. The player emits one pulse-density bit per microsecond. The remaining half-cycle count sets a descending ramp, and the player complements the pulses on alternate halves. The Pmod’s analog filter smooths the stream into a triangle. Each sounding note starts at its peak. Rests and idle hold the pin low. Outputs 0–6 drive the note letter on the onboard digit. Its decimal point shares output 7 and can glow during tones. Both Pmods take 3.3 V and ground from their respective headers. [TT audio pinout](https://tinytapeout.com/specs/pinouts/#audio-output) · [Audio Pmod schematic](https://github.com/MichaelBell/tt-audio-pmod/blob/main/tt-audio-pmod.pdf) · [Demo-board design](https://github.com/TinyTapeout/tt-demo-pcb)

The QSPI Pmod on BIDIR J15 uses the Winbond W25Q128JV flash. Its factory quad-enable setting supports the player's single-lane mode-0 read (`0x03`). MISO is an ASIC input, and the other seven BIDIR pins are ASIC outputs while the project is selected. The player holds both RAM selects high and issues only reads. [QSPI Pmod pinout](https://github.com/mole99/qspi-pmod#pinout) · [Winbond read command, section 8.2.6](https://www.mouser.com/datasheet/2/949/w25q128jv_revf_03272018_plus-1489608.pdf#page=29)
