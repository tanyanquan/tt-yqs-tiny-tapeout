# Le Poisson Steve with an optional flash song library

The chip plays the original eight bars of *Le Poisson Steve* from an on-chip ROM. Select song 0, leave the QSPI header empty and cue playback. Steve opens on E4 and plays for 16 seconds, or 8 seconds at double speed. The optional Tiny Tapeout QSPI Pmod adds 63 starting addresses for scores or recorded audio. Both use the same one-bit output.

**Set the clock once to 16 MHz.** The player recognizes PWM records automatically. It advances melody counters once every 16 clocks, so a melody tick is still 1 µs. Scores from the 79/159 experiment work unchanged. Re-encode older recordings for full-range PWM. Repack earlier scores that used millisecond duration units.

To hear the chip simulation, open `eight-bars.wav` in the **test-results** artifact of the **test** workflow. The WAV captures the dedicated audio output at normal speed. [Regenerate the WAV locally](test/README.md)

## Try the three-song library

| Song number | Song | Storage | Normal duration |
| --- | --- | --- | --- |
| 0 | Le Poisson Steve | On chip | 16 s |
| 1 | Harbor Lights | QSPI flash | 8 s |
| 2 | Bubble Trail | QSPI flash | 4 s |

To hear Steve on the Tiny Tapeout demo board, connect the audio Pmod to the output header, select the project, set the clock to **16 MHz**, and pulse reset with all input switches low. Raise `ui[0]` to play. For the two external demo tunes, run the packer with Python 3 or download the `qspi-song-library` artifact from the branch's **test** workflow and unzip it.

```sh
python3 score/pack.py -o build/songs.bin
```

1. Plug the memory Pmod into **BIDIR** on a Tiny Tapeout demo board. Use the Tiny Tapeout Flasher to program and verify `songs.bin` at decimal offset **0**. This replaces the contents of the affected flash sectors. A shorter image preserves previously programmed slots beyond its end. [Official flash programming guide](https://tinytapeout.com/guides/configure-flash-qspi-pmod/)
2. For playback, select the project, run the project clock at **16 MHz**, and pulse reset with start low. Set `ui[7:2]` to the song number and `ui[1]` to 0 for normal tempo or 1 for double. Raise `ui[0]` to play. A second cue during playback is ignored. Reset stops playback.
3. The display shows the current note letter and blanks during rests. An erased external slot stays silent. On the Arty A7, JD can stay empty for Steve. Use the QSPI board on JD for songs 1–63 or the Arty A7-100T onboard flash build for songs 16–63. [Arty build and pinout](fpga/README.md)

## Add a song

Give each song a text file with one 4/4 bar per line. A bar totals 16 musical ticks. After tempo conversion, each note or rest must span 2–65,534 duration units. The packer rejects one-unit events because that duration is reserved for PWM. A written sixteenth note still uses one musical tick. `E4:4` holds E for a quarter note, `R:2` inserts an eighth rest, and `~D4:14` ties D into the next bar.

Write flats with a lowercase `b` and sharps with `#`. This one-bar score plays two pairs of notes.

```text
Db4:4 C#4:4 Bb4:4 A#4:4
```

The digit shows `d`, `C`, `b`, then `A`. Within each pair you hear the same pitch twice. If you tie two spellings of the same pitch, the sound continues and the digit keeps the first letter.

Specify files in slot order. The leading `-` skips the reserved slot 0. This example puts Harbor Lights in slot 1 and Bubble Trail in slot 2 at 100 BPM.

```sh
python3 score/pack.py --bpm 100 -o build/my-library.bin - score/harbor_lights.txt score/bubble_trail.txt
```

Repack the original text at its original tempo when updating a slot. This command packs a score saved as `my-song.txt` for slot 5 at 120 BPM.

```sh
python3 score/pack.py --slot 5 --bpm 120 -o build/slot5.bin my-song.txt
```

Program and verify `build/slot5.bin` at the decimal offset printed by the packer (1310720 for slot 5). Slots 1–63 keep their original addresses. Slot 0 plays Steve from the chip. [Pinout and binary format](docs/info.md) · [Simulation](test/README.md)

## Play recorded audio at 16 MHz

Use an integer PCM WAV (8, 16, 24 or 32 bits). The encoder mixes the channels to mono, peak-normalizes, interpolates between samples and carries rounding error into the next pulse. The Arty listening test used 44.1 kHz mono audio. The encoder maps silence to 50% duty and the two extremes to 0% and 100%. Start at low volume because the signal swing can be twice that of older clips. The output rate is the number of PWM pulses per second.

```sh
python3 score/encode_pwm.py clip.wav --slot 1 -o build/clip.bin
```

Program and verify this compact file at **262144** (0x040000) on the external flash. Check the printed slot range first. A 20-second clip occupies slots 1–62, replacing the demo tunes there. It takes 16,000,004 bytes including the end marker. Only select the first slot to play the entire clip. The encoder rejects overflow.

Set the project clock to **16 MHz**, reset with start low, select slot 1 and raise start with `ui[1]` **high** for 200 kHz PWM. The [Tiny Tapeout Audio Pmod](https://github.com/MichaelBell/tt-audio-pmod) recommends at least 200 kHz. For experimental 100 kHz playback, encode with `--normal` and play with `ui[1]` **low**. A 20-second clip then takes 8,000,004 bytes. Match the switch to the file so the pulse widths and playback rate are correct. The digit shows A throughout a clip. The repository contains no audio recording.

## Combine a recording and a single note

A 20-second 200 kHz clip starting in slot 1 leaves slot 63 free. To put a standalone A4 there, save `A4:16` as a one-bar score called `a4.txt`. At 480 BPM the bar lasts half a second.

```sh
python3 score/pack.py --slot 63 --bpm 480 -o build/a4.bin a4.txt
```

Program this eight-byte payload at **16515072** (0xFC0000). Leave the clock at 16 MHz. Cue slot 1 with fast timing for the clip, then release start and cue slot 63 with normal timing for A4. Slot 0 always plays Steve. A new cue after playback needs no reset.

## Silicon art

A 27 × 18 µm fish swimming toward an eighth note sits between two vertical power stripes on Metal4. [Artwork generator](macros/draw_fish.py)

![Metal4 fish with feet swimming toward an eighth note](macros/fish.png)
