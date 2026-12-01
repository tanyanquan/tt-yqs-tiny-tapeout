## How it works

This one-bit melody player plays eight bars of the supplied lead for *Le Poisson Steve*. E4 begins on beat one of bar 1. The D4 on the last half-beat of bar 4 ties into the first three and a half beats of bar 5. Listen for one continuous D4 followed by C4. At 120 BPM the D4 runs from 7.75 to 9.75 seconds after the cue. The eight bars last 16 seconds at 120 BPM or 8 seconds at double speed.

The chip uses a single 1 MHz clock. Each event pairs a pitch or rest with a duration in sixteenth notes. The player selects a precomputed square-wave divider for the transposed pitch. Each sixteenth lasts 125 ms at normal speed or 62.5 ms at double speed. Rests hold the audio pin low. To edit the phrase, change `score/lead.txt` and run `python score/generate.py` from the repository root.

## How to test

1. Select the project on the demo board and set the clock to 1 MHz. Start with all input switches low for the original key and tempo. Drive `rst_n` low for at least one rising clock edge, then release it.
2. Set `ui_in[1]` low for 120 BPM or high for 240 BPM. The chip samples this setting when playback starts.
3. Choose a transposition with switches 2 through 5. Their values are 1, 2, 4 and 8 semitones respectively. Add the values of the switches you turn on. Switch 6 low raises the pitch and high lowers it. A sum of 12 or more selects one octave. For example, switch 2 alone raises the opening E4 to F4. Switches 4, 5 and 6 together lower it to E3. The player reads the switches at the start of each note. Settle them before the note you want to change.
4. Set switch 7 high to see the transpose amount before you cue. The digit reads 0 through 9, then A, b, C for 10, 11 and 12. Switch 6 gives the direction. With switch 7 low the digit follows the sounding note (A, b, C, d, E, F, G) and blanks during rests and idle. Sharps use the same letter as their natural, so F and F-sharp both show F. You can change views while playing.
5. Raise `ui_in[0]` on the backing track's entry downbeat. The ASIC passes the cue through two flip-flops. Playback starts two clock periods after the first edge that samples the high input (about 2–3 µs from a switch transition at 1 MHz). Keep the tempo and initial pitch settings stable through that edge. Listen on `uo_out[7]`. A held start plays once. Release start for at least one rising clock edge and press again after the phrase ends to replay. Reset stops playback on the next rising clock edge and blanks the digit. A cue held through reset must be released and pressed again.

## External hardware

On the Tiny Tapeout demo board, use the Audio Pmod on the dedicated output header. Its mono input shares `uo_out[7]` with the board's decimal point, so the dot can glow during a note. The seven letter segments use active-high outputs 0 through 6 in A through G order. All bidirectional drivers are disabled.

On a Digilent Arty A7, plug the MuseLab PMOD-AUDIO v1.2 into JA with power off, matching the GND and 3V3 contacts. The speaker signal is on physical JA7 (FPGA pin D13). Use the `muselab` build with the MuseLab PMOD-SWITCH v1.0 on JB and PMOD-LED v1.1 on JC. It maps the two header rows to the printed switch and LED numbers and drives the LEDs active-low. Flip S1 on to cue the phrase. D0–D6 show the sounding letter's segments and D7 follows the audio. Play the backing track through the laptop.

The default Arty build uses BTN0 to cue, BTN1 to reset, SW0 for speed and SW1 for display mode. Set SW3 through SW0 to the desired semitone magnitude and press BTN2 for up or BTN3 for down to store it. The generic `dip` build supports a conventional eight-switch Pmod on JB and active-high LEDs on JC. BTN1 resets every build.
