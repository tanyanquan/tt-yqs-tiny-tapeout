# Simulate and listen

From the repository root, run these commands in Bash with Python 3.11, its venv module, GNU Make and Icarus Verilog installed.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r test/requirements.txt
cd test
make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

Listen to `output/eight-bars.wav` for the original key and `output/eight-bars-plus-seven.wav` for the melody a perfect fifth higher. Both recordings sample the observed transitions of `uo_out[7]` at 48 kHz and contain 768,000 mono samples covering 16 seconds from the cue. A low pin maps to silence and a high pin to half amplitude. To write the WAVs elsewhere, run the following from `test/` with the same environment active.

```sh
WAV_PATH="$PWD/eight-bars.wav" TRANSPOSE_WAV_PATH="$PWD/eight-bars-plus-seven.wav" make -B SIM=icarus
python -m cocotb_tools.check_results results.xml
```

The tests read the note names and sixteenth-note lengths from `score/lead.txt` and calculate the expected pin edges using equal-tempered pitches and the 1 MHz clock. At 120 BPM, eight bars of 4/4 take 16 seconds. At double speed the same pitches take eight seconds. The tests check every audio edge and rest, measure pitch from rising edges within each note, and switch the speed input during playback to check that speed is latched at the cue.

The opening `~D4:14` of bar 5 continues the `D4:2` at the end of bar 4. The reference model combines explicitly tied durations. A separate pin check measures the last edge before the bar line and the first edge after it, at both tempos. In the original key those edges should be 1,703 µs apart. Another test moves the pitch switches during the first portion of the tie and checks that the D sustains until the following C takes the new setting.

The ASIC samples the raw cue in two synchronization stages. The pin tests measure the first note two cycles after the first edge sampling a high cue. They also exercise a high cue on the sole reset edge and rearm it by sampling a low cue for one edge. At both speeds, a synchronized cue on the last busy clock is ignored and a synchronized cue one clock later restarts the opening. The tests reset during the first sounding note of the replay and check that holding start through reset release keeps the pin silent. A further fast rendition checks a cue held continuously through the end of the phrase.

The transpose tests measure opening-note edges for every sign and magnitude switch pattern, including both zero settings and the codes above twelve. Full-score runs check the seven-segment glyph near the start, middle and end of each event, audio and display silence during rests, and audio edge times in the original key, seven semitones up, and an octave down. One performance changes the switches during a sounding note and again during a later rest, checking that each new setting takes effect at the following event. The checks include the low G2 and high G6 reached by the supplied score.

With `ui_in[7]` high the display previews the live magnitude. The tests check every magnitude and sign in idle, switch between views mid-note, preview a new magnitude during a silent rest, and reset with magnitude view selected.

To inspect the pin trace, run `gtkwave tb.fst tb.gtkw` from `test/`. The trace omits the free-running clock to keep the waveform file compact.

For gate-level simulation, place the hardened project's functional netlist in `test/gate_level_netlist.v` and set `PDK_ROOT` to the directory containing `gf180mcuD/`. From `test/`, run the same score and pin checks against the cell models.

```sh
make -B SIM=icarus GATES=yes
python -m cocotb_tools.check_results results.xml
```
