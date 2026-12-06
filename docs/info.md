## Aquarium mode

With power off, select a row for the Pmods you have. Audio means the Tiny Tapeout Audio Pmod. An arrow means the second module plugs into the first. Check the 3.3 V and ground pins and physical clearance before applying power.

| Pmods | Reset | OUTPUT | BIDIR |
| --- | --- | --- | --- |
| None | All off | Empty | Empty |
| Audio | All off | Audio | Empty |
| QSPI | All off | Empty | QSPI |
| Audio + QSPI | All off | Audio | QSPI |
| LCD | `0xAC` | LCD | Empty |
| LCD + QSPI | `0xAC` | LCD | QSPI |
| LCD + Audio | `0xAA` | LCD | Audio |
| LCD + Audio + QSPI | `0xAA` | LCD | Audio → QSPI |

**Never attach an unmodified QSPI Pmod directly to BIDIR in `0xAA` mode.** The [Audio Pmod](https://github.com/MichaelBell/tt-audio-pmod) uses BIDIR 7 for audio and pulls its downstream bit 7 high to deselect PSRAM B.

On a dedicated QSPI Pmod, the [board designer](https://github.com/mole99/qspi-pmod#pinout) provides an optional CS2 trace cut to disable PSRAM B. This isolates it from BIDIR 7 and leaves flash and PSRAM A available. See the [revision and continuity checks](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/blob/main/fpga/AQUARIUM.md#optional-cs2-disconnect) before modifying hardware. The standard connections above need no modification.

Run the project at **16 MHz**. Hold only the listed switches high while `rst_n` is low and through release. S1 corresponds to `ui_in[0]`. All other reset patterns select the seven-segment digit.

- **Silent aquarium** — `0xAC` uses S3, S4, S6 and S8. Outputs 6 and 7 both drive LCD RESET#. BIDIR 7 stays high. Steve’s mouth still follows the score or animation mask.
- **Stacked audio** — `0xAA` uses S2, S4, S6 and S8. Both LCD reset outputs are active as in `0xAC`. Connect the optional flash downstream of Audio.
- **Alternative audio wiring** — `0xA8` uses S4, S6 and S8. Connect OUTPUT → Audio → LCD and leave BIDIR empty or plug QSPI directly into it. Output 6 drives RESET# and output 7 drives audio. The Audio Pmod pulls downstream pin 10 high through 1 kΩ, so a panel with reset on that contact relies on software reset. See the [wiring guide and jumper fallback](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/blob/main/fpga/AQUARIUM.md).

After reset, clear all switches. Select the slot and speed, then raise S1. With no QSPI, leave S3–S8 low for slot 0. The selected wiring stays active until the next reset.

The seven-segment digit shows notes and animation masks only in normal mode. In aquarium mode, OUTPUT 0–3 drive CS#, MOSI, D/C and SCK respectively. Outputs 4 and 5 stay low. The MuseLab 0.96-inch ST7735S receives 4 MHz mode-0 SPI. The first complete picture takes about 0.72 seconds. Each new frame takes 51.202 ms. Steve swims automatically and opens his mouth when any segment bit is set at the start of a frame.

**Test status** — The LCD worked directly on Arty A7-100T JD, including startup, turning and singing. A second JTAG test with JD10 held high after configuration and JD9 pulsed worked on startup and after BTN1. A separate Arty test ran the Tiny Tapeout top at 16 MHz. All four reset selections worked after clearing the switches and cueing slot 0, including silent mouth movement in `0xAC`. That test used separate headers to emulate the wiring. Simulation covered all 256 reset patterns. Both physical Audio Pmod stacks and the fabricated ASIC remain untested.

## How it works

The player uses one **16 MHz** clock and one audio pin. Slot 0 plays the eight-bar vocal melody of Tomo’s *Le Poisson Steve* from on-chip ROM. It begins on E4 with no opening rest. D4 is tied across bars 4 and 5. The chip plays the lead alone. Cue it against a separate backing track if desired.

Holding S1 adds a closing rest to slot 0. At normal tempo each pass lasts 21.18096 seconds (16 seconds of melody and 5.18096 seconds of silence). At double tempo it lasts 10.59048 seconds (8 seconds of melody and 2.59048 seconds of silence). For one pass, lower S1 during the melody. If S1 is low when the last note ends or goes low during the closing rest, the player replaces the remaining pause with a 10.24 ms release check. Each bounce high restarts the check. The digit stays blank. Allow at least 11 ms with S1 low after the last note and any bounce before raising S1 again. Rests within the melody and flash slots keep their own timing.

An optional Tiny Tapeout QSPI Pmod supplies scores and recordings in slots 1–63. Slot N starts at byte N × 262144. Slot 0 never accesses flash. The player issues one mode-0 SPI read (command `0x03` and a 24-bit address), then fetches each 32-bit record while the previous one plays. SCK runs at 8 MHz and pauses low between reads. The next word takes 64 project clocks, leaving 16 clocks before even the shortest frame ends.

| Input | Function |
| --- | --- |
| `ui_in[0]` | Raise S1 while idle to start. Hold high to loop. |
| `ui_in[1]` | Low for normal score tempo or 100 kHz PWM, high for double tempo or 200 kHz PWM |
| `ui_in[2]` to `ui_in[7]` | Slot selection, with weights 1, 2, 4, 8, 16 and 32 respectively |

Lower S1 during playback for a single pass. Leaving S1 high repeats the built-in melody, flash score or PWM clip. The chip samples slot and speed at the start of each pass. A change during playback takes effect on the next pass. Reset stops playback and requires a fresh low-to-high transition.

Only the closing rest of slot 0 filters release bounce. Use a clean edge for short clips or empty slots. The seven-segment digit shows the written note letter, blanks on rests and idle, and shows A or an embedded animation for PWM.

### Flash records

Each flash record is a big-endian four-byte word. The low 16 bits select the format. Duration 1 always plays a single PWM frame. A note or rest lasts 2–65,534 units, up to 10.48544 seconds at normal speed.

| Bits | Square-wave score | PWM |
| --- | --- | --- |
| 31–25 | Letter in 31–29, upper four pitch bits in 28–25 | Segment mask G through A (bit 25 lights A) |
| 24 | Pitch bit 8 | Reserved, encoder writes 1 and player ignores it |
| 23–16 | Low eight pitch bits | High time in 62.5 ns clocks |
| 15–0 | Duration in units of 160 µs or 80 µs | 1 |

For scores, letter 0 means rest and 1–7 mean A–G. Bits 28–16 give the full 13-bit half-period in µs. Use zero for a rest.

Pack a PWM frame as `(mask << 25) | (1 << 24) | (width << 16) | 1`. All 128 masks work, including blank. The default letter A uses mask `0x77`. For example, `81 28 00 01` lights only G at 200 kHz silence. The player holds the mask until the next frame. Use `--display linear` for an LED row or choose `mouth`, `vu`, `spinner` or `blank` with the WAV encoder.

A four-bit counter advances the melody timers every 16 clocks. Pitch and duration are independent. The opening E4, `A5 ED 0C 35`, toggles every 1,517 µs for 500 ms at normal tempo or 250 ms at double tempo. Db4 and C#4 share a pitch and display d and C respectively.

PWM drives the pin high for the encoded width, then low for the rest of the frame. Use widths 0–80 at 200 kHz (5 µs) or 0–160 at 100 kHz (10 µs). Idle and score rests drive low. Recorded silence uses 50% duty. At 200 kHz, `EF 28 00 01` gives silence and `EF 00 00 01` holds the pin low for one frame.

Terminate every stream with `00 00 00 00`. Slots set only the starting address. Reads continue into adjacent slots and can wrap around flash. A zero duration ends the pass. If at least one event played and S1 is still high, the player starts a new pass. Flash playback has a short gap for the new SPI command and first record. An immediate stop, duration 65,535 (including erased flash), or a sounding score note with a zero half-period leaves the player idle until another cue. Zero-width PWM is valid.

## How to test

The following steps use seven-segment mode. For the aquarium, use the wiring and reset pattern above.

1. With power off, connect the Audio Pmod to **OUTPUT**. Choose Piezo for the sounder or Phono for the jack. Start at low volume. Leave **BIDIR** empty for the built-in test.
2. Select the project at **16 MHz**. For ETR DIP control, set `mode = ASIC_MANUAL_INPUTS`, `clock_frequency = 16000000` and `uio_oe_pico = 0`. With all inputs low, hold `rst_n` low for at least one rising clock edge and release it. Allow three clocks with start low.
3. Raise S1. The digit shows E. Keep S1 high and check for another opening E4 after 21.18096 seconds. Lower S1 during the repeat and let it finish. Set S2 high, then raise and lower S1 for one 8-second pass at the same pitch without the closing rest.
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
