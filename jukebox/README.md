# Steve’s jukebox

Play 42 single-voice melodies and six medleys on the 16 MHz player. Slot 63 strings all 42 tunes together in one 20,188-byte score, including its stop word. That’s **20 min 27 s** at normal tempo or **10 min 13 s** at double tempo. Steve stays in ROM at slot 0.

## Listen before flashing

[Download the jukebox ZIP](https://raw.githubusercontent.com/tanyanquan/tt-yqs-tiny-tapeout/main/jukebox/Steve-Hits.zip) and unpack it into `build/jukebox/`, or run this command from the repository root with Python 3.11.

```sh
python score/jukebox.py
```

Open `build/jukebox/Steve-Hits.html` locally in a browser. Search by title, composer or slot, then select **Preview** to hear a quiet approximation of the square wave. The switch diagram updates with the selection and tempo. The other output, `build/jukebox/songs-from-0x400000.bin`, contains only the 12 MiB song area.

## Choose a song

Once the jukebox is installed, lower S1 and leave S2 off for normal tempo. Add the weights of the switches you turn on. S3 through S8 are worth **1, 2, 4, 8, 16, 32** respectively. Turn on S2 for double tempo at the same pitch.

| Selection | Slot | Address switches on |
| --- | ---: | --- |
| Le Poisson Steve | 0 | None |
| Für Elise | 16 | S7 |
| Rondo alla Turca | 17 | S7 + S3 |
| Korobeiniki | 32 | S8 |
| Twinkle, Twinkle, Little Star | 48 | S8 + S7 |
| Jingle Bells | 55 | S8 + S7 + S5 + S4 + S3 |
| **Play all 42** | **63** | **S3 through S8** |

Raise S1 to start. Lower it after the music starts for one pass, or hold it to loop. On the Arty with MuseLab switches, clear all switches and tap BTN1 to stop immediately and return to normal mode. Selecting a reserved slot (1–15) while S1 is high blocks the next repeat on the onboard build. Lower S1 before changing tracks.

| Collection | Individual tunes | First seven | Whole collection |
| --- | --- | --- | --- |
| Classical | 16–29 | 30 | 31 |
| Folk | 32–45 | 46 | 47 |
| Singalongs and festive favourites | 48–54 and 55–61 | — | 62 |

## Install the song area

**Back up flash first. This replaces every byte from `0x400000` through `0xFFFFFF`**, including the default onboard demos, diagnostics or recordings in slots 16–63. Writing at address zero on the Arty would erase the FPGA boot image.

### Arty A7-100T with the onboard player already installed

1. Follow steps 1–2 of [the Vivado flash backup procedure](../fpga/README.md#standalone-boot-and-flash-backup). Keep the 16 MiB backup outside the build directory.
2. From the repository root, run the command below in the Vivado Tcl console.

   ```tcl
   write_cfgmem -format mcs -size 16 -interface SPIx1 -loaddata [list up 0x400000 [file normalize build/jukebox/songs-from-0x400000.bin]] [file normalize build/jukebox/jukebox.mcs]
   ```

3. Check the data range in the generated `.prm` file. In **Program Configuration Memory Device**, select `jukebox.mcs`, choose **only the configuration file address range** (`use_file`), and enable erase, blank check, program and verify. Keep power connected throughout.
4. Read back all 16 MiB to a new file. Check that the first 4 MiB match the backup and the remaining bytes match the jukebox binary. With power off, check JP1 for QSPI boot. Reconnect power and wait for DONE.

### External 16 MiB QSPI Pmod

Use the [external flash instructions](../README.md#program-the-external-qspi-pmod) with a programmer that supports a **byte offset of `0x400000`** and range erase. Verify the same 12 MiB range after programming. This keeps the jukebox slot numbers identical on both devices. Follow the [wiring table](../README.md#choose-your-pmods) before playback.

## Edit the arrangements

Edit [melodies.json](melodies.json) and rebuild. Keep the individual slot numbers in the table above. Each entry gives the title, credit, quarter-note tempo in BPM and a space-separated sequence of pitches and durations. In `E4:4 F#4:2 R:2 Bb4:8`, the numbers count sixteenth notes and `R` means silence. The generator adds short articulation gaps and a 0.6-second pause after each tune, then rebuilds the medleys and the guide.

Copy the rebuilt `build/jukebox/Steve-Hits.zip` into `jukebox/` before publishing. Run `python -m unittest discover -s score` to check the records, medleys, preview and download. The [jukebox regression](../score/test_jukebox.py) also pins the SHA-256 of the 12 MiB region read back from the Arty. An intentional score change will change that digest. Review the new image and update the expected digest if you publish a different set.

## Music credits

The first two arrangements adapt the treble lines from public-domain MIDI editions on the Mutopia Project.

- Beethoven’s [Für Elise](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=931&lang=en), maintained by Stelios Samelis.
- Mozart’s [Rondo alla Turca](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=108), maintained by Rune Zedeler and Chris Sawer.

The other 40 melodies were arranged from memory, so phrasing and notes may differ from published scores. The guide also previews the project’s existing [Steve score](../score/lead.txt), which is separate from the 42 tunes in flash.
