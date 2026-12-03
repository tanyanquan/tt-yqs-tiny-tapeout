## How it works

Song 0 is the complete eight-bar *Le Poisson Steve* lead. An on-chip ROM feeds the player directly, with flash chip-select high and the serial clock low throughout playback. The clock divider, note timer, display and speaker are shared with songs 1–63.

Set the project clock to **16 MHz** for all playback. The player checks each flash record as it arrives. Letter A, duration 1 and a width from 0 through 160 together select PWM. Every other playable record, including every on-chip note, uses melody timing. The score packer reserves duration 1 exclusively for the PWM encoder. It accepts 2–65,534 units for every note or rest.

A PWM tick is one project clock (62.5 ns). For melodies a four-bit counter enables the timers once every 16 clocks (1 µs). A melody note starts high and toggles every half-period. A PWM frame stays high only for its programmed width, then stays low for the rest of the frame. Zero width holds the pin low for the entire frame. Full width holds it high.

The optional 16 MiB QSPI Pmod uses single-lane mode-0 SPI (03h, 24-bit address). SCK runs at 8 MHz for both scores and clips. The player fetches the next 32 bits in 64 clocks, within even the shortest 80-clock record. SCK pauses low between fetches. Both PSRAMs stay deselected.

Slot N starts at N × 262144 bytes for N from 1 to 63. The first 256 KiB are reserved. The score packer limits a song to one slot. PWM clips can continue across slot boundaries in the same read until the final stop word. Reserve every slot the encoder reports. Earlier 79/159 scores remain compatible. Re-encode older clips to use the full output range. Repack older scores that use millisecond durations.

| Bits in the big-endian 32-bit record | Meaning |
| --- | --- |
| 31–29 | 0 for rest or 1–7 for A–G. PWM uses A. |
| 28–16 | Score half-period in µs (1–8191) or 0 for rest. For PWM this field gives the high time in 62.5 ns clocks. |
| 15–0 | 1–65,534 units. Each unit lasts 160 playback ticks with `ui_in[1]` low or 80 with it high. |

Zero or 65,535 units end playback. A nonzero letter with zero half-period also stops playback except for the valid zero-width PWM word `20 00 00 01`. Erased flash therefore stops the player.

- The opening E4 is `A5 ED 0C 35`. It toggles every 1,517 melody ticks for 3,125 units, lasting 500 ms or 250 ms at double speed. The score packer rounds cumulative event boundaries to avoid drift. Tied D4 plays continuously across bars 4 and 5. Written flats and sharps retain their letters, so Db4 and C#4 sound alike and display d and C.
- With fast timing, widths of 0–80 clocks cover 0–100% duty in each 5 µs frame (200 kHz). The encoder maps silence to 50% duty, so `20 28 00 01` is high for 40 clocks and low for 40. Normal timing uses separately encoded 100 kHz clips with widths of 0–160 clocks. Idle drives the pin low.

## How to test

1. With power off, plug the Tiny Tapeout Audio Pmod into **OUTPUT**. Set its jumper to **Piezo** for the onboard sounder or **Phono** for the 3.5 mm jack. Built-in Steve plays with BIDIR empty.
2. To play the external songs as well, fit the Tiny Tapeout QSPI Pmod directly into **BIDIR**. Program and verify a score library at offset 0 or a compact clip at the offset printed by the encoder. Disconnect the flasher and return the board to playback mode, for example by cycling power. Leave all eight BIDIR pins as inputs on the demo board's RP2 (`uio_oe_pico = 0`) so the ASIC and flash control the bus. [Flash programming](https://tinytapeout.com/guides/configure-flash-qspi-pmod/) · [Demo-board controls](https://tinytapeout.com/guides/get-started-demoboard-etr/#uio_oe_pico)
3. Select the project and set its clock to 16 MHz. Hold start low, apply active-low reset for at least one rising clock edge, then release reset. Allow the synchronizer to see the low cue before starting.
4. Set `ui_in[7:2]` to a six-bit binary slot number and `ui_in[1]` to the desired score speed or the clip setting (high by default, low for `--normal`). Hold them stable before and through the rising start cue on `ui_in[0]`. The chip latches both for this playback. Slot 0 begins on E4, shows E on the digit and plays for 16 seconds, or 8 seconds at double speed.
5. Release start and raise it again after playback to replay. A cue held high through reset must first be released. An end marker silences the speaker and blanks the digit.

## External hardware

| Header | Connection |
| --- | --- |
| BIDIR 0, 1, 2, 3 | Flash chip-select, MOSI, MISO, SPI clock |
| BIDIR 4, 5 | Flash IO2 and IO3 held high |
| BIDIR 6, 7 | PSRAM A and B chip-selects held high |
| Dedicated outputs 0–6 | Seven-segment A through G, active-high |
| Dedicated output 7 | Square-wave or PWM audio |

On the ETR demo board, OUTPUT J16 pin 10 carries `uo_out[7]` to the Audio Pmod's buffered input. The one-bit waveform feeds the Pmod's analog filter. Outputs 0–6 drive the note letter on the onboard digit. Its decimal point shares output 7 and can glow during tones. Both Pmods take 3.3 V and ground from their respective headers. [TT audio pinout](https://tinytapeout.com/specs/pinouts/#audio-output) · [Audio Pmod schematic](https://github.com/MichaelBell/tt-audio-pmod/blob/main/tt-audio-pmod.pdf) · [Demo-board design](https://github.com/TinyTapeout/tt-demo-pcb)

The QSPI Pmod on BIDIR J15 uses the Winbond W25Q128JV flash. Its factory quad-enable setting supports the player's single-lane mode-0 read (`0x03`). MISO is an ASIC input, and the other seven BIDIR pins are ASIC outputs while the project is selected. The player holds both RAM selects high and issues only reads. [QSPI Pmod pinout](https://github.com/mole99/qspi-pmod#pinout) · [Winbond read command, section 8.2.6](https://www.mouser.com/datasheet/2/949/w25q128jv_revf_03272018_plus-1489608.pdf#page=29)
