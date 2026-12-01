# Le Poisson Steve flash song library

This experimental TTGF26d design plays any of 64 monophonic songs from a Tiny Tapeout QSPI Pmod. Reprogram the flash to change the music. The original eight bars of *Le Poisson Steve* occupy slot 0 and play in 16 seconds at normal speed. The chip keeps double speed, the note-letter display, one-bit speaker output and the Metal4 fish. Six former transpose/display inputs now select a song. Each score specifies its pitches and tempo before programming.

## Try the three-song library

| Song number | Song | Normal duration | First letter |
| --- | --- | --- | --- |
| 0 | Le Poisson Steve | 16 s | E |
| 1 | Harbor Lights | 8 s | D |
| 2 | Bubble Trail | 4 s | G |

Run the packer with Python 3 or download the `qspi-song-library` artifact from the branch's **test** workflow and unzip it.

```sh
python3 score/pack.py -o build/songs.bin
```

1. Plug the memory Pmod into **BIDIR** on a Tiny Tapeout demo board. Use the Tiny Tapeout Flasher to program and verify `songs.bin` at decimal offset **0**. This replaces the contents of the affected flash sectors. A shorter image preserves previously programmed slots beyond its end. [Official flash programming guide](https://tinytapeout.com/guides/configure-flash-qspi-pmod/)
2. For playback, select the experimental design, run the project clock at **1 MHz**, and pulse reset with start low. Set `ui[7:2]` to the song number and `ui[1]` to 0 for normal tempo or 1 for double. Raise `ui[0]` to play. A second cue during playback is ignored. Reset stops playback.
3. Connect the audio Pmod to the output header. The display shows the current note letter and blanks during rests. An erased slot stays silent. The Arty A7 prototype uses the same flash image and adds the QSPI board on JD. [Arty build and pinout](fpga/README.md)

## Add a song

Give each song a text file with one 4/4 bar per line. A bar totals 16 ticks. `E4:4` holds E for a quarter note, `R:2` inserts an eighth rest, and `~D4:14` ties D into the next bar. Specify files in slot order, inserting `-` for an empty intermediate slot. For example, this puts Steve in slot 0 and Harbor Lights in slot 2 at 100 BPM.

```sh
python3 score/pack.py --bpm 100 -o build/my-library.bin score/lead.txt - score/harbor_lights.txt
```

For a single-slot update, pack one score at its own BPM and program that small file at decimal offset `song_number × 262144`. For example, slot 1 starts at 262144. This also lets different songs have different tempos. Tune names and authoring data stay on the host. [Pinout and binary format](docs/info.md) · [Simulation](test/README.md)

## Silicon art

A 27 × 18 µm fish swimming toward an eighth note sits between two vertical power stripes on Metal4. [Artwork generator](macros/draw_fish.py)

![Metal4 fish with feet swimming toward an eighth note](macros/fish.png)
