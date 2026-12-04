## Experimental aquarium mode

With the 16 MHz clock running, hold the selected switches high and all others low during reset and through release. Then choose any of the 64 slots and set the speed before raising S1. Every pattern except `0xA8`, `0xAA` and `0xAC` selects the seven-segment wiring below.

**Original aquarium (`0xA8`, S4, S6 and S8)** — Plug the Audio Pmod into OUTPUT and optional QSPI directly into BIDIR.

Use a MuseLab 0.96-inch ST7735S display with individual jumpers. Outputs 0, 1, 2, 3 and 6 drive CS#, MOSI, D/C, SCK and RESET# respectively. Outputs 4 and 5 stay low. Output 7 still drives the Audio Pmod. On the TT Audio Pmod v1.0 downstream header J2 use pins 1–4 and 9 for these five signals. Pin 10 is pulled high through 1 kΩ. Do not connect it to reset. Power off before wiring, use 3.3 V and common ground, and check the actual LCD reset contact by continuity to the panel connector J1 pin 6. The schematic and reference pin assignment disagree. Use the [wiring table](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/blob/experiment/steve-aquarium-st7735-turn/fpga/AQUARIUM.md).

**Stacked aquarium (`0xAA`, S2, S4, S6 and S8)** — Connect the LCD to OUTPUT. Outputs 0–5 are unchanged from `0xA8`. Outputs 6 and 7 both drive RESET#. Check the LCD pin orientation and physical clearance before plugging it in. Plug the [TT Audio Pmod](https://github.com/MichaelBell/tt-audio-pmod) into BIDIR and optional QSPI into its downstream header. The chip holds `uio[6:4]` high and sends audio on `uio[7]`. The Audio Pmod pulls downstream bit 7 high to deselect PSRAM B. **Never connect QSPI directly to BIDIR in `0xAA` mode.**

**Silent aquarium (`0xAC`, S3, S4, S6 and S8)** — Connect the LCD to OUTPUT as in `0xAA` and optional QSPI directly to BIDIR. Both outputs 6 and 7 drive RESET#. The chip holds `uio[7:4]` high. No pin carries audio, but Steve's mouth still follows the score or animation mask. Without flash, clear the slot switches after reset to play slot 0.

The LCD receives a 4 MHz mode-0 SPI stream. The first complete frame takes approximately 0.72 seconds from reset release. Each following frame takes 51.202 ms. The mouth samples the note or animation mask at the start of each frame. The shortened startup sequence and physical module are unverified.

## How it works

The player uses one **16 MHz** clock and one audio pin. Slot 0 plays the eight-bar vocal melody of Tomo’s *Le Poisson Steve* from on-chip ROM. It begins on E4 with no opening rest. D4 is tied across bars 4 and 5. The chip plays the lead alone. Cue it against a separate backing track if desired.

An optional Tiny Tapeout QSPI Pmod supplies scores and recordings in slots 1–63. Slot N starts at byte N × 262144. Slot 0 never accesses flash. The player issues one mode-0 SPI read (command `0x03` and a 24-bit address), then fetches each 32-bit record while the previous one plays. SCK runs at 8 MHz and pauses low between reads. The next word takes 64 project clocks, leaving 16 clocks before even the shortest frame ends.

| Input | Function |
| --- | --- |
| `ui_in[0]` | Start once on a rising edge while idle |
| `ui_in[1]` | Low for normal score tempo or 100 kHz PWM, high for double tempo or 200 kHz PWM |
| `ui_in[2]` to `ui_in[7]` | Slot selection, with weights 1, 2, 4, 8, 16 and 32 respectively |

Set slot and speed before the cue. The chip latches both when it accepts start. The two-stage synchronizer passes switch bounce, so use a clean edge for short clips or empty slots. The display shows the written note letter, blanks on rests and idle, and shows A or an embedded animation for PWM.

### Flash records

Each record is a big-endian four-byte word. Legacy PWM uses letter A, duration 1 and width 0–160. Animated PWM uses duration 1 and bit 24 set. The score packer reserves duration 1. A note or rest lasts 2–65,534 units, up to 10.48544 seconds at normal speed.

| Bits | Square-wave score | Legacy PWM |
| --- | --- | --- |
| 31–29 | 0 for a rest, 1–7 for A–G | 1 |
| 28–16 | Half-period in µs, 0 for a rest | High time in 62.5 ns clocks |
| 15–0 | Duration in units of 160 µs or 80 µs | 1 frame |

For animated PWM, bits 31–25 directly drive segments G through A (bit 25 lights A), bit 24 is 1, bits 23–16 hold the pulse width and bits 15–0 are 1. Pack a frame as `(mask << 25) | (1 << 24) | (width << 16) | 1`. All 128 masks work, including blank. For example, `81 28 00 01` lights only G at 200 kHz silence. The player holds the mask until the next frame. Bit 24 remains part of the pitch for multi-unit notes. Use `--display linear` for an LED row or choose `mouth`, `vu`, `spinner` or `blank` with the WAV encoder. Only the default `letter` format works on earlier players.

A four-bit counter advances the melody timers every 16 clocks. Pitch and duration are independent. The opening E4, `A5 ED 0C 35`, toggles every 1,517 µs for 500 ms at normal tempo or 250 ms at double tempo. Db4 and C#4 share a pitch and display d and C respectively.

PWM drives the pin high for the encoded width, then low for the rest of the frame. Use widths 0–80 at 200 kHz (5 µs) or 0–160 at 100 kHz (10 µs). Idle and score rests drive low. Recorded silence uses 50% duty. At 200 kHz, `20 28 00 01` gives silence and `20 00 00 01` holds the pin low for one frame.

Terminate every stream with `00 00 00 00`. Slots set only the starting address. Reads continue into adjacent slots and can wrap around flash. A duration of 0 or 65,535 stops playback, including erased flash. A zero half-period stops a sounding score note. Zero-width PWM is valid.

## How to test

1. With power off, connect the Audio Pmod to **OUTPUT**. Choose Piezo for the sounder or Phono for the jack. Start at low volume. Leave **BIDIR** empty for the built-in test.
2. Select the project at **16 MHz**. For ETR DIP control, set `mode = ASIC_MANUAL_INPUTS`, `clock_frequency = 16000000` and `uio_oe_pico = 0`. With all inputs low, hold `rst_n` low for at least one rising clock edge and release it. Allow three clocks with start low.
3. Raise start. The digit shows E and Steve plays for 16 seconds. Holding start high must not repeat the song. Lower start, set bit 1 high and cue again for 8 seconds at the same pitch. Reset during playback stops it. Release start before cueing again.
4. For flash playback, power down and fit the QSPI Pmod on **BIDIR**. Follow the [flash guide](https://tinytapeout.com/guides/configure-flash-qspi-pmod/). Program the [demo library](https://github.com/tanyanquan/tt-yqs-tiny-tapeout#program-the-external-qspi-pmod) at byte 0 or a compact payload at its printed offset. Return the board to playback mode and reset. With bit 1 low, the demo library plays Harbor Lights in slot 1 for 8 seconds and Bubble Trail in slot 2 for 4 seconds.
5. For recordings, match bit 1 to the encoded file. Use high for the default 200 kHz carrier recommended by the [Audio Pmod designer](https://github.com/MichaelBell/tt-audio-pmod) or low for a separate 100 kHz file encoded with `--normal`. Both settings use the same SPI clock.

## External hardware

The table shows seven-segment mode. See the aquarium wiring above for `0xA8`, `0xAA` and `0xAC`.

| Header | Connection |
| --- | --- |
| OUTPUT 0–6 | Seven-segment A through G, active high |
| OUTPUT 7 | Mono audio on `uo_out[7]`, shared with the decimal point |
| BIDIR 0–3 | Flash CS#, MOSI, MISO, SCK respectively |
| BIDIR 4–5 | Flash IO2 and IO3 held high |
| BIDIR 6–7 | Both PSRAM chip selects held high |

The Pmods use 3.3 V and ground from their headers. The player reads the Winbond flash in single-lane mode. MISO is the only BIDIR input while selected. Keep the demo board’s RP2 drivers off on this bus. Without a flash module, select only slot 0.

[ETR controls](https://tinytapeout.com/guides/get-started-demoboard-etr/) · [Audio pinout](https://tinytapeout.com/specs/pinouts/#audio-output) · [QSPI pinout](https://github.com/mole99/qspi-pmod#pinout)
