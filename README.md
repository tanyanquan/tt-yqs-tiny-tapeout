# Le Poisson Steve on Tiny Tapeout

The TTGF26d bring-up score plays **A4, rest, A4, E5** in two seconds at 120 BPM. The 1 MHz Tiny Tapeout wrapper drives the Audio Pmod on dedicated output 7. The Arty A7 wrapper runs the same core from its 100 MHz oscillator and drives JA1.

- [Pinout, wiring and cue procedure](docs/info.md)
- [Run cocotb and export the simulated audio pin to WAV](test/README.md)
- [Build and listen on an Arty A7](fpga/README.md)

## Replacing the score

Edit the event count and pitch/duration rows together in `src/melody_score.v`. A row contains a precomputed half-period reload and 1 to 15 sixteenth-note ticks. A zero reload encodes silence. For a pitched note, use the nearest integer to 1,000,000 divided by twice its frequency, then subtract one. Pitch and tempo are independent. If a phrase needs a longer held note, widen the duration field and counter together.

For the opening title and “palala” hook, use a confirmed monophonic MIDI or a list of notes, octaves, rests and lengths. Include the vocal pickup or first onset relative to a timestamp or downbeat in the exact backing track. A leading rest in the table preserves a pickup offset from the cue. Update the expected score in the pin tests and audition the new capture against that track.

## Workshop revision

The GDS workflow hardens one GF180 tile at the 1 MHz demo clock period, runs precheck and exercises the routed netlist. The docs workflow builds the project datasheet. The default branch also publishes the layout viewer.

Before submitting project **#6783**, check that the intended commit has passing GDS and docs runs. Compare the portal's repository URL to the Verilog repository and use **Change** if the URLs differ. Select **Submit a new revision** and verify the commit. Repeat the GDS, timing, pin tests and listening check whenever the score changes.

[Verilog project and Actions guide](https://tinytapeout.com/guides/advanced-workshop/create-gds-from-vga-playground/) · [Changing a submitted repository](https://tinytapeout.com/guides/change-project-repo/)
