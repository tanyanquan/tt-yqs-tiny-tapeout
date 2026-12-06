# Check playback with an external QSPI Pmod

Use this optional image to isolate pitch, timing, display and flash issues. It works with the 16 MHz Tiny Tapeout design and the Arty JD build. The generator writes a local file only.

Run from the repository root with Python 3.11.

```sh
python3 score/diagnostics.py -o build/diagnostics.bin
python3 -m unittest discover -s score -p test_diagnostics.py
```

**Back up the external Pmod before programming.** Writing this 16 MiB image at byte 0 replaces the entire library, including any recordings. Never write it to the Arty onboard flash, where it would overwrite the boot image. Follow the [external flash instructions](../README.md#program-the-external-qspi-pmod) and verify the programmed data.

These Tiny Tapeout tests use seven-segment mode. With power off, disconnect the LCD, plug QSPI directly into BIDIR and connect the Audio Pmod to OUTPUT for listening. Hold all switches off through reset release before selecting a test. Never use `0xAA` with QSPI directly on BIDIR because audio would drive the RAM B chip select.

Start at low volume. **For slots 5 and 6, power down, remove the Audio Pmod and use a high-impedance scope probe on OUTPUT 7 with a common ground.** Abrupt full-scale transitions can cause loud clicks. On the Arty MuseLab JD build, probe JA7 instead.

## Select a test

Set S2 and the listed address switches before raising S1. Leave unlisted switches off. Lower S1 during playback to finish after one pass, or keep S1 high to repeat the test. On Tiny Tapeout, S1 through S8 correspond to `ui_in[0]` through `ui_in[7]`. Reset stops playback. Slot 63 needs all six address switches.

| Slot | Address switches on | S2 | Expected output |
| --- | --- | --- | --- |
| 0 | None | Off | Built-in Steve for 16 s, even with the flash unplugged. Hold S1 for a 5.18096 s rest before repeating. Lower S1 during the song for one pass. At the end or during the closing rest, S1 must stay low for 10.24 ms to re-arm. |
| 1 | S3 | Off | A4 for 2 s, with edges 1,136 µs apart (440.14 Hz) |
| 2 | S4 | Off | A4, B4, C5, D5, E5, F5, G5 and a rest, 500 ms each. The digit shows A, b, C, d, E, F, G, then blanks. |
| 3 | S3 + S4 | Off | A4, rest, A4, rest, 500 ms each |
| 4 | S5 | On | 250 ms of a 1 kHz sine after filtering. The pin duty cycle varies from 25% to 75%. |
| 5 | S3 + S5 | On | Scope only. Nine duty steps from 0% to 100% in 12.5 percentage point increments, 30 ms each |
| 6 | S4 + S5 | On | Scope only. Alternating 0% and 100% frames give a 100 kHz square wave for 250 ms. |
| 7 | S3 + S4 + S5 | On | C5 for 500 ms, the 250 ms sine, then E5 for 500 ms. The digit shows C, A, E without another cue. |
| 63 | S3–S8 | Off | C5, E5, G5 for 1 s total at the highest slot start, `0xFC0000` |

Slots 8–62 are erased and should stop immediately. The PWM tests use 80 clocks per frame (5 µs). S2 stays high for all of slot 7, including its double-tempo notes. On a scope, check for an 8 MHz SCK burst on BIDIR 3 with flash CS low on BIDIR 0 during each external test. Slot 0 keeps CS high.
