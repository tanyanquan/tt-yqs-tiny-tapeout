## How it works

This one-bit melody player plays eight bars of the supplied lead for *Le Poisson Steve*. E4 begins on beat one of bar 1. Listen for a fresh D4 attack at the start of bar 5, immediately after the D4 at the end of bar 4. The eight bars last 16 seconds at 120 BPM or 8 seconds at double speed.

The chip uses a single 1 MHz clock. The score pairs a precomputed square-wave divider with a duration in sixteenth-note ticks. Each tick lasts 125 ms at normal speed or 62.5 ms at double speed. Rests hold the output low. To edit the phrase, change `score/lead.txt` and run `python score/generate.py` from the repository root to regenerate the hardware table.

## How to test

1. Select the project on the demo board and set the clock to 1 MHz. Hold start low. Drive `rst_n` low for at least one rising clock edge, then release it.
2. Set `ui_in[1]` low for 120 BPM or high for 240 BPM. The chip samples this setting when playback starts.
3. Raise `ui_in[0]` across a rising clock edge. The first E4 starts on that edge. Listen on `uo_out[7]` for eight bars. A held start plays once. Release start for at least one rising clock edge and press again after the phrase ends to replay it. Reset stops playback on the next rising clock edge.
4. For a live cue, start the accompaniment on the laptop and raise start on the downbeat where E4 should enter. Choose that downbeat by ear in your backing track. The other dedicated outputs stay low and all bidirectional drivers are disabled.

## External hardware

On the Tiny Tapeout demo board, use the Audio Pmod on the dedicated output header. Its mono audio signal is `uo_out[7]`.

On a Digilent Arty A7, select the bitstream matching the 35T or 100T marking. A one-cycle enable every 100 cycles of the 100 MHz oscillator runs the same melody core. BTN1 resets, SW0 selects speed and BTN0 cues playback. Release BTN0 for at least 10 ms after reset. A press takes about 10 ms to qualify.

With power off, jumper Arty JA1 (`ja[0]`, G13) to the MuseLab PMOD-AUDIO v1.2 input **IL** on J1 pin 1. Connect 3V3 to J1 pin 6 and GND to J1 pin 5. Connect a speaker across the two J2 speaker terminals. The 3.5 mm jack on this module is an input. Play the laptop backing track through its own audio output.
