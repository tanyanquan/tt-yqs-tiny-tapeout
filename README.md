# Le Poisson Steve — triangle voice experiment

The chip plays the original eight bars of *Le Poisson Steve* from an on-chip ROM. Select song 0, leave the QSPI header empty and cue playback. Steve opens on E4 and plays for 16 seconds, or 8 seconds at double speed. The optional Tiny Tapeout QSPI Pmod adds 63 user-programmable songs. Both sources share the note-letter display and one-bit pulse-density modulated (PDM) triangle output.

To hear the chip simulation, open `eight-bars.wav` in the **test-results** artifact of the **test** workflow. The WAV averages the simulated 1 MHz pin stream and filters it for playback. To compare with the original square wave, load the [Arty triangle bitstream](fpga/README.md) over JTAG and power-cycle to restore your existing flash build. [Regenerate the WAV locally](test/README.md)

## Try the three-song library

| Song number | Song | Storage | Normal duration |
| --- | --- | --- | --- |
| 0 | Le Poisson Steve | On chip | 16 s |
| 1 | Harbor Lights | QSPI flash | 8 s |
| 2 | Bubble Trail | QSPI flash | 4 s |

To hear Steve on the Tiny Tapeout demo board, connect the audio Pmod to the output header, select the project, set the clock to **1 MHz**, and pulse reset with all input switches low. Raise `ui[0]` to play. For the two external demo tunes, run the packer with Python 3 or download the `qspi-song-library` artifact from the branch's **test** workflow and unzip it.

```sh
python3 score/pack.py -o build/songs.bin
```

1. Plug the memory Pmod into **BIDIR** on a Tiny Tapeout demo board. Use the Tiny Tapeout Flasher to program and verify `songs.bin` at decimal offset **0**. This replaces the contents of the affected flash sectors. A shorter image preserves previously programmed slots beyond its end. [Official flash programming guide](https://tinytapeout.com/guides/configure-flash-qspi-pmod/)
2. For playback, select the experimental design, run the project clock at **1 MHz**, and pulse reset with start low. Set `ui[7:2]` to the song number and `ui[1]` to 0 for normal tempo or 1 for double. Raise `ui[0]` to play. A second cue during playback is ignored. Reset stops playback.
3. The display shows the current note letter and blanks during rests. An erased external slot stays silent. On the Arty A7, JD can stay empty for Steve. Use the QSPI board on JD for songs 1–63 or the Arty A7-100T onboard flash build for songs 16–63. [Arty build and pinout](fpga/README.md)

## Add a song

Give each song a text file with one 4/4 bar per line. A bar totals 16 ticks. `E4:4` holds E for a quarter note, `R:2` inserts an eighth rest, and `~D4:14` ties D into the next bar.

Write flats with a lowercase `b` and sharps with `#`. This one-bar score plays two pairs of notes.

```text
Db4:4 C#4:4 Bb4:4 A#4:4
```

The digit shows `d`, `C`, `b`, then `A`. Within each pair you hear the same pitch twice. If you tie two spellings of the same pitch, the sound continues and the digit keeps the first letter.

Specify files in slot order. The leading `-` skips the reserved slot 0. This example puts Harbor Lights in slot 1 and Bubble Trail in slot 2 at 100 BPM.

```sh
python3 score/pack.py --bpm 100 -o build/my-library.bin - score/harbor_lights.txt score/bubble_trail.txt
```

Older flash images still play with the display letters they were built with. If a song shows `C` where you wrote `Db4`, repack its original text score at the original tempo and reflash that slot. This command packs a score saved as `my-song.txt` for slot 5 at 120 BPM.

```sh
python3 score/pack.py --slot 5 --bpm 120 -o build/slot5.bin my-song.txt
```

Program and verify `build/slot5.bin` at the decimal offset printed by the packer (1310720 for slot 5). Slots 1–63 keep their original addresses. Slot 0 plays Steve from the chip. [Pinout and binary format](docs/info.md) · [Simulation](test/README.md)

## Silicon art

A 27 × 18 µm fish swimming toward an eighth note sits between two vertical power stripes on Metal4. [Artwork generator](macros/draw_fish.py)

![Metal4 fish with feet swimming toward an eighth note](macros/fish.png)
