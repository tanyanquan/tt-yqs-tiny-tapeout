## How it works

The player uses one **16 MHz** clock and one audio pin. Slot 0 plays the eight-bar vocal melody of Tomo’s *Le Poisson Steve* from on-chip ROM. It begins on E4 with no opening rest. D4 is tied across bars 4 and 5. The chip plays the lead alone. Cue it against a separate backing track if desired.

An optional Tiny Tapeout QSPI Pmod supplies scores and recordings in slots 1–63. Slot N starts at byte N × 262144. Slot 0 never accesses flash. The player issues one mode-0 SPI read (command `0x03` and a 24-bit address), then fetches each 32-bit record while the previous one plays. SCK runs at 8 MHz and pauses low between reads. The next word takes 64 project clocks, leaving 16 clocks before even the shortest frame ends.

| Input | Function |
| --- | --- |
| `ui_in[0]` | Start once on a rising edge while idle |
| `ui_in[1]` | Low for normal score tempo or 100 kHz PWM, high for double tempo or 200 kHz PWM |
| `ui_in[2]` to `ui_in[7]` | Slot selection, with weights 1, 2, 4, 8, 16 and 32 respectively |

The player samples the slot and speed at the synchronized cue. Changing switches while busy does not alter playback. The display shows the written note letter, blanks on rests and idle, and shows A for PWM.

### Flash records

Each record is a big-endian four-byte word. A flash record with letter A, duration 1 and width 0–160 selects PWM. The score packer reserves duration 1 and accepts 2–65,534 units for each note or rest.

| Bits | Square-wave score | PWM recording |
| --- | --- | --- |
| 31–29 | 0 for a rest, 1–7 for A–G | 1 |
| 28–16 | Half-period in µs, 0 for a rest | High time in 62.5 ns clocks |
| 15–0 | Duration in units of 160 µs or 80 µs | 1 frame |

A four-bit counter advances the melody timers every 16 clocks. Pitch and duration are independent. The opening E4, `A5 ED 0C 35`, toggles every 1,517 µs for 500 ms at normal tempo or 250 ms at double tempo. Db4 and C#4 share a pitch and display d and C respectively.

Each PWM frame drives the pin high for the encoded width, then low for the remainder. A 200 kHz frame lasts 80 clocks (5 µs), with widths 0–80. A 100 kHz frame lasts 160 clocks (10 µs), with widths 0–160. Silence is 50% duty. At 200 kHz, `20 28 00 01` gives silence and `20 00 00 01` holds the pin low for one frame.

Terminate every stream with `00 00 00 00`. A duration of 0 or 65,535 stops playback, so erased flash also stops. A sounding score letter with zero half-period is invalid and stops playback. A zero-width PWM frame is valid. A recording can cross slot boundaries without a gap. Cue its first slot to hear the complete clip.

## How to test

1. With power off, connect the Audio Pmod to **OUTPUT**. Choose Piezo for the sounder or Phono for the jack. Start at low volume. Leave **BIDIR** empty for the built-in test.
2. Select the project and set its clock to **16 MHz**. For physical DIP control on an ETR board, use `mode = ASIC_MANUAL_INPUTS` and `uio_oe_pico = 0`. Keep all eight inputs low, assert `rst_n` low for at least one rising clock edge, then release it. Allow at least three clocks with start low.
3. Raise start. The digit shows E and Steve plays for 16 seconds. Holding start high must not repeat the song. Lower start, set bit 1 high and cue again for 8 seconds at the same pitch. Reset during playback stops it. Release start before cueing again.
4. For flash playback, power down and fit the QSPI Pmod on **BIDIR**. Follow the [flash guide](https://tinytapeout.com/guides/configure-flash-qspi-pmod/). Program the [demo library](https://github.com/tanyanquan/tt-yqs-tiny-tapeout#program-the-external-qspi-pmod) at byte 0 or a compact payload at its printed offset. Return the board to playback mode and reset. With bit 1 low, the demo library plays Harbor Lights in slot 1 for 8 seconds and Bubble Trail in slot 2 for 4 seconds.
5. For recordings, match bit 1 to the encoded file. Use high for the default 200 kHz carrier recommended by the [Audio Pmod designer](https://github.com/MichaelBell/tt-audio-pmod) or low for a separate 100 kHz file encoded with `--normal`. Both settings use the same SPI clock.

## External hardware

| Header | Connection |
| --- | --- |
| OUTPUT 0–6 | Seven-segment A through G, active high |
| OUTPUT 7 | Mono audio on `uo_out[7]`, shared with the decimal point |
| BIDIR 0–3 | Flash CS#, MOSI, MISO, SCK respectively |
| BIDIR 4–5 | Flash IO2 and IO3 held high |
| BIDIR 6–7 | Both PSRAM chip selects held high |

The Pmods use 3.3 V and ground from their headers. The player reads the Winbond flash in single-lane mode. MISO is the only BIDIR input while selected. Keep the demo board’s RP2 drivers off on this bus. Without a flash module, select only slot 0.

[ETR controls](https://tinytapeout.com/guides/get-started-demoboard-etr/) · [Audio pinout](https://tinytapeout.com/specs/pinouts/#audio-output) · [QSPI pinout](https://github.com/mole99/qspi-pmod#pinout)
