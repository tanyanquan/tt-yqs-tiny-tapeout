# Le Poisson Steve on Tiny Tapeout

The TTGF26d chip plays the supplied lead for **eight bars of *Le Poisson Steve***. In the original key the opening note is E4. The input switches transpose the melody in semitones up to an octave in either direction. The seven-segment digit can show the sounding note or the selected transposition magnitude. The phrase lasts 16 seconds at 120 BPM and 8 seconds at double speed in every key. The 1 MHz Tiny Tapeout wrapper drives the Audio Pmod on dedicated output 7. The Arty A7 wrapper runs the same core from its 100 MHz oscillator and drives the MuseLab speaker on physical JA7.

- [Pinout, wiring and cue procedure](docs/info.md)
- [Run cocotb and export the simulated audio pin to WAV](test/README.md)
- [Build and listen on an Arty A7](fpga/README.md)

## Replacing the score

Each line of the score is one bar of 16 sixteenth-note ticks. For example, `E4:4` holds E4 for one beat and `R:2` rests for half a beat. Prefix a continuation with `~` to tie it to the preceding note. Bar 4 ends with `D4:2` and bar 5 opens with `~D4:14`, giving one four-beat D4. Each sounding event can span up to 16 ticks, including ties. Unmarked repeats each have their own attack. [Edit the score](score/lead.txt)

Regenerate the hardware table from the repository root.

```sh
python score/generate.py
```

The generator writes the Verilog score with precomputed pitch dividers. The tests render the audio pin so you can audition a new score before connecting a Pmod. For the original A4, rest, A4, E5 test phrase, see the [bring-up milestone](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/tree/9fc1059).

## Silicon art

A fish swimming toward an eighth note occupies a 27 × 18 µm macro on Metal4. Its lower-left corner is at (183.48, 70) µm in the tile, between two vertical power stripes. The [drawing script](macros/draw_fish.py) regenerates the GDS and the preview with `python-gdsii` and Pillow.

![Metal4 fish with feet swimming toward an eighth note](macros/fish.png)

## Workshop revision

The GDS workflow hardens one GF180 tile at the 1 MHz demo clock period, runs precheck and exercises the routed netlist. The docs workflow builds the project datasheet. The default branch also publishes the layout viewer.

Before submitting project **#6783**, check that the intended commit has passing GDS and docs runs. Compare the portal's repository URL to the Verilog repository and use **Change** if the URLs differ. Select **Submit a new revision** and verify the commit. Repeat the GDS, timing, pin tests and listening check whenever the score changes.

[Verilog project and Actions guide](https://tinytapeout.com/guides/advanced-workshop/create-gds-from-vga-playground/) · [Changing a submitted repository](https://tinytapeout.com/guides/change-project-repo/)
