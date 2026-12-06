# Le Poisson Steve on Tiny Tapeout

Steve sings an eight-bar melody and swims on an optional 160×80 MuseLab ST7735S LCD. With no Pmods, the demo board’s seven-segment digit shows his notes. See the [wiring guide](fpga/AQUARIUM.md) and [ASIC reset selection](docs/info.md#aquarium-mode).

The one-tile GF180 player runs at **16 MHz**. Slot 0 plays the [eight-bar vocal melody](score/lead.txt) of Tomo’s *Le Poisson Steve* as square waves. Holding S1 adds a closing rest timed for the [YouTube Short](https://www.youtube.com/shorts/V4ygI1MzwFA). The melody lasts 16 seconds at normal tempo or 8 seconds at double tempo. The optional rest adds 5.18096 or 2.59048 seconds respectively. The lead starts immediately on E4 and holds D4 across bars 4 and 5. For a live demo, play the backing track separately and cue the chip on the opening note.

An optional 16 MiB QSPI Pmod adds 63 starting addresses for scores and full-range PWM recordings. The player recognizes each record automatically. Both formats use the same project clock.

Try [Steve’s jukebox](jukebox/README.md) for 42 melodies, six medleys and an offline switch guide with audio previews. With this optional library installed, slot 63 plays the whole collection in about 20 minutes.

## Choose your Pmods

Power off before wiring. Check the connector orientation, 3.3 V and ground pins, and clearance between modules. **Audio** means the Tiny Tapeout Audio Pmod with its pass-through header. An arrow means the second module plugs into the first. These are the intended Tiny Tapeout connections. See [what has been tested](#what-has-been-tested) before stacking modules.

| Pmods available | Reset selection | OUTPUT | BIDIR |
| --- | --- | --- | --- |
| None | All off | Empty | Empty |
| Audio | All off | Audio | Empty |
| QSPI | All off | Empty | QSPI |
| Audio + QSPI | All off | Audio | QSPI |
| LCD | `0xAC` | LCD | Empty |
| LCD + QSPI | `0xAC` | LCD | QSPI |
| LCD + Audio | `0xAA` | LCD | Audio |
| LCD + Audio + QSPI | `0xAA` | LCD | Audio → QSPI |

**Never plug an unmodified QSPI Pmod directly into BIDIR in `0xAA` mode.** Audio occupies BIDIR 7. The [Audio Pmod](https://github.com/MichaelBell/tt-audio-pmod) pulls downstream bit 7 high to keep PSRAM B deselected.

**Optional hardware modification for a dedicated QSPI Pmod.** Resetting with slot 42, double speed and S1 off selects `0xAA`. If you want to prevent accidental selection of PSRAM B even when the Pmod is plugged directly into BIDIR, see the [CS2 disconnect option](fpga/AQUARIUM.md#optional-cs2-disconnect). Steve uses only flash. The standard wiring above needs no cuts.

### Select the wiring at reset

With the 16 MHz clock running, turn on only the listed switches and hold them through reset release. S1 is input bit 0. All other patterns select the seven-segment digit.

| Pattern | Switches on | What happens |
| --- | --- | --- |
| `0xAC` | S3, S4, S6, S8 | Silent aquarium. Both OUTPUT 6 and 7 reset the LCD. Steve’s mouth still follows the score or animation mask. |
| `0xAA` | S2, S4, S6, S8 | Same LCD reset wiring, with audio on BIDIR 7. |
| `0xA8` | S4, S6, S8 | Alternative for either LCD + Audio row. Use OUTPUT → Audio → LCD. Leave BIDIR empty or connect QSPI directly. |

In `0xA8`, OUTPUT 6 pulses RESET# and OUTPUT 7 drives audio. The Audio Pmod pulls downstream pin 10 high. If the LCD takes reset on that contact, it relies on software reset. Test the stack before relying on it. The [wiring guide](fpga/AQUARIUM.md#wiring-with-the-power-disconnected) covers the reset jumper fallback.

**After reset, clear the switches.** The aquarium starts swimming automatically. The wiring stays latched until the next reset. Choose a [slot and speed](#select-a-song), then raise S1 to cue playback. With no QSPI, leave S3–S8 off for the built-in tune. Lower S1 during the song for one pass, or leave it high to loop.

**Note display** — Only normal mode shows letters or seven-segment animations on the digit. In all aquarium modes, the LCD uses those pins. Steve opens his mouth if any bit of the internal note or animation mask is set when the frame starts. The LCD does not draw the note letter.

### What has been tested

- **Arty A7-100T with the LCD directly on JD** — The picture, turns and singing worked with reset pulses on JD9 and JD10. After a power cycle and JTAG reload, the aquarium also started and recovered after BTN1 with JD9 pulsed and JD10 driven high after configuration. These builds always enabled the aquarium.
- **Mode selection on the Arty** — A separate JTAG test ran the actual Tiny Tapeout top at 16 MHz with the built-in tune. All four modes worked after clearing the switches and cueing S1. Normal mode gave sound and note LEDs. The aquarium sang audibly in `0xA8` and `0xAA` and silently in `0xAC`. The FPGA adapter routed signals to separate headers to emulate the wiring. It did not use external flash.
- **ASIC verification** — A local sweep checked all 256 reset patterns. The [RTL and gate-level tests](test/README.md) exercised all three aquarium modes and normal playback. The [GDS workflow](.github/workflows/gds.yaml) runs precheck and formal equivalence for each build. See [Verify a tapeout revision](#verify-a-tapeout-revision) for the checks to review.
- **Still to test** — The actual Audio → LCD and Audio → QSPI stacks, mechanical fit on the Tiny Tapeout board and fabricated silicon. Driving JD10 high after FPGA configuration does not reproduce the Audio Pmod’s 1 kΩ pull-up during power-up.

[Pinout and record format](docs/info.md) · [Arty A7 guide](fpga/README.md) · [Simulation and WAV](test/README.md) · [GitHub Actions](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions)

## Hear Steve on the demo board

1. With power off, plug the Tiny Tapeout Audio Pmod into **OUTPUT**. Start at low volume. Leave **BIDIR** empty for slot 0.
2. Select `tt_um_tanyanquan_le_poisson_steve` and run the project at **16 MHz**. On an ETR board use manual inputs for the DIP switches. Leave the controller’s bidirectional drivers off. See the [ETR setup guide](https://tinytapeout.com/guides/get-started-demoboard-etr/).
3. Set all eight inputs low, pulse active-low reset, then raise `ui_in[0]`. The digit shows E. Leave start high and listen for the opening E4 again after 21.18096 seconds. Lower start during the repeat and let that pass finish.
4. Set `ui_in[1]` high, raise start and lower it again. Steve plays at the same pitch for 8 seconds and returns to idle. Reset stops playback on the next clock edge. A start held through reset needs a fresh low-to-high transition.

For the ETR board’s physical DIP switches, add or update this section in the board’s `config.ini`. The [firmware](https://github.com/TinyTapeout/tt-micropython-firmware/blob/main/src/ttboard/demoboard.py) stops the project clock if a project section omits `clock_frequency`.

```ini
[tt_um_tanyanquan_le_poisson_steve]
mode = ASIC_MANUAL_INPUTS
clock_frequency = 16000000
uio_oe_pico = 0
start_in_reset = no
```

Restart the board, select the project and pulse reset with start low. The ASIC synchronizes start through two flip-flops. Mechanical bounce can cue again if an empty slot or very short clip finishes before the switch settles. Use a clean edge for those tests. The Arty wrapper requires a stable 10 ms release and a stable 10 ms press.

For a preview without hardware, download **test-results** from a successful [test run](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/workflows/test.yaml) and play `eight-bars.wav`. The WAV contains the simulated pin output. The repository includes no backing track or recorded song.

## Select a song

The Tiny Tapeout inputs and the Arty’s MuseLab switches use the same logical order. Set the slot and speed before the cue. The player samples both at the start of each pass, including repeats. For example, turning on S2 halfway through Steve doubles the tempo on the next pass.

| Tiny Tapeout | MuseLab | Function |
| --- | --- | --- |
| `ui_in[0]` | S1 | Raise while idle to start. Hold high to loop. Lower to finish the current pass. |
| `ui_in[1]` | S2 | Low for normal score tempo or 100 kHz PWM. High for double tempo or 200 kHz PWM. |
| `ui_in[2]` through `ui_in[7]` | S3 through S8 | Add the enabled weights 1, 2, 4, 8, 16 and 32, respectively. |

| Content | Tiny Tapeout or Arty JD | Arty 100T onboard | Normal / fast |
| --- | --- | --- | --- |
| Steve, built in (S1 held) | 0 | 0 | 21.18096 s / 10.59048 s |
| Harbor Lights | 1 | 16 | 8 s / 4 s |
| Bubble Trail | 2 | 17 | 4 s / 2 s |

For a repeating video, align the first E4 with the opening frame and hold S1. At 16 MHz, the closing rest rounds to 32,381 units of 160 µs each. Including two clocks to restart, consecutive E4 cues are 21.180960125 seconds apart at normal speed or 10.590480125 seconds apart at double speed. With a 21.181-second video and the nominal clock, the audio starts about 40 µs earlier on each repeat.

Only slot 0 has this closing rest. For one pass, lower S1 during the melody. If S1 is low when the last note ends or goes low during the closing rest, the player waits for 10.24 ms of continuous low before accepting a new cue. A bounce high restarts that wait. Leave S1 off for at least 11 ms after the melody ends and the switch settles, then raise it to cue another song. Rests within the melody and all flash records keep their full duration.

These are the **default library** assignments. The Arty onboard wrapper protects the first 4 MiB of boot flash by blocking slots 1–15. Its [separate recording example](fpga/README.md#recorded-audio-in-slot-18) uses S4 + S7 for slot 18 and S2 high for 200 kHz. The ASIC and JD Pmod can start at any external slot from 1 to 63.

## Program the external QSPI Pmod

Run the commands from the repository root with Python 3.11. For the two demos, download the **qspi-song-library** artifact or build the same image locally.

```sh
python3 score/pack.py -o build/songs.bin
```

With power off, fit the memory Pmod on **BIDIR**. Use the [Tiny Tapeout Flasher](https://tinytapeout.github.io/tinytapeout-flasher/) and the [official guide](https://tinytapeout.com/guides/configure-flash-qspi-pmod/#flashing-your-qspi-pmod). A store-bought module already has quad mode configured. This player uses standard single-lane reads. Back up data you need before erasing sectors.

| File | Program at | Contents |
| --- | --- | --- |
| `songs.bin` from the command above | Byte 0 on the external Pmod | Reserved prefix followed by slots 1 and 2 |
| `pack.py --slot N` or `encode_pwm.py --slot N` | Byte N × 262,144 | Compact payload with no leading padding |
| `pack.py --onboard` | `0x400000` on an Arty A7-100T | 12 MiB library for the [onboard build](fpga/README.md#arty-a7-100t-onboard-flash) |

**Never write the external image at address zero on the Arty’s onboard flash.** That address contains the boot bitstream. Verify the programmed range, disconnect the flasher and power off to restore the playback wiring shown above. A blank slot reads as erased flash and stops. With no flash attached, use slot 0 only.

**Looping from flash.** Keep S1 high through the end of a score or PWM clip to start a fresh SPI read at the selected slot. Allow a brief gap while the player reads the first record. An empty slot, erased flash or an invalid note stops playback until a fresh cue.

**Slots set the starting address only.** The player reads continuously across slot boundaries. End custom streams with `00 00 00 00`, as both encoders do. Without a stop, playback can run into another song or wrap to address zero on a flash that supports wraparound. On the Arty this could expose the boot data to playback even though the wrapper blocks direct cues into that region.

For first hardware tests, the [optional diagnostic library](score/diagnostics.md) includes a sustained A4, a display scale, timed rests, PWM patterns, a mixed stream and a jingle in slot 63. It replaces the entire **external** flash image. Use a scope with the speaker disconnected for slots 5 and 6.

## Write a square-wave score

Each line is one 4/4 bar containing 16 sixteenth-note ticks. `E4:4` is a quarter note, `R:2` an eighth rest and `~D4:14` a continuation of the preceding D4. A tie keeps the oscillator phase and the first spelling. This bar plays two enharmonic pairs.

```text
Db4:4 C#4:4 Bb4:4 A#4:4
```

The digit shows d, C, b, A. The pitch is identical within each pair. Save the example as `my-song.txt` and pack it for slot 5, or pack multiple files in slot order with a leading `-` for the built-in slot. The packer rejects filenames in slot 0. To put a copy of Steve on flash, use `python3 score/pack.py --slot 5 -o build/slot5.bin score/lead.txt`.

```sh
python3 score/pack.py --slot 5 --bpm 120 -o build/slot5.bin my-song.txt
python3 score/pack.py --bpm 100 -o build/my-library.bin - score/harbor_lights.txt score/bubble_trail.txt
```

The compact slot 5 file starts at byte 1,310,720. For a single A4 lasting 500 ms, write `A4:16` at 480 BPM. The packer fits up to **65,535 notes or rests** plus a stop word in one 256 KiB slot. A tied note uses one record.

The text format accepts note names from B1 through B9, including accidentals. B#9 is also accepted. A4 uses a 1,136 microsecond half-period (440.14 Hz). The integer divider rounds pitches more coarsely at high frequencies.

The packer rounds musical boundaries to hardware units. Each event must fit 2–65,534 units. Duration 1 is reserved for PWM. At 120 BPM the shortest written note is a sixteenth, about 125 ms at normal speed. The [binary format](docs/info.md#flash-records) allows a wider range.

| Score timing | Unit | Shortest packed event | Longest packed event |
| --- | ---: | ---: | ---: |
| Normal | 160 µs | 320 µs | 10.48544 s |
| Double speed | 80 µs | 160 µs | 5.24272 s |

To change the built-in melody, edit [lead.txt](score/lead.txt), run `python3 score/generate_steve_rom.py` and rebuild the design. The generator appends a single rest specified in microseconds by `CLOSING_US` after the eight written bars. The generated ROM is fixed in silicon. External songs can be replaced after fabrication.

## Play recorded audio at 16 MHz

Use an integer PCM WAV with 8, 16, 24 or 32 bits per sample. The encoder mixes to mono, normalizes the peak, interpolates between samples and carries rounding error into the next frame. The Arty comparison used 44.1 kHz mono source audio. The carrier determines flash use independently of the input sample rate.

| Encoding | S2 | Clocks per frame | High-time range | Bytes per second |
| --- | --- | --- | --- | --- |
| 200 kHz, default | ON | 80 | 0–80 | 800,000 |
| 100 kHz, `--normal` | OFF | 160 | 0–160 | 400,000 |

```sh
python3 score/encode_pwm.py clip.wav --slot 1 -o build/clip.bin
python3 score/encode_pwm.py clip.wav --slot 1 --normal -o build/clip-100k.bin
```

Choose **one** file for slot 1 and program it at byte **262144** (`0x040000`). The [Audio Pmod designer](https://github.com/MichaelBell/tt-audio-pmod) recommends at least 200 kHz. Match S2 to the file. Switching S2 alone changes playback speed and duty cycle. Both settings clock SPI at 8 MHz, so 100 kHz leaves more time between reads but gives each bit the same timing budget.

A 20-second 200 kHz recording uses 16,000,004 bytes including the stop word. It replaces slots 1–62 and leaves slot 63 free. A clip has no intermediate stops. Selecting a later occupied slot starts partway through the audio, advancing 327.68 ms per slot at 200 kHz. The default display is A (segment mask `0x77`).

### Animate the seven-segment display

Every PWM frame carries a seven-bit display mask, including `--display letter`. In digit mode, slot 0 and ordinary scores show their note letters.

```sh
python3 score/encode_pwm.py clip.wav --slot 1 --display mouth -o build/singing.bin
```

Choose `linear` (a bar that fills from D6 toward D0 on a row of LEDs), `mouth` (four mouth shapes), `vu` (zero to three horizontal bars), `spinner` (one clockwise step every 100 ms), or `blank` (A–G off). In seven-segment mode the audio pin also drives the decimal point. For the Arty onboard example use slot 18 and the [data-only programming steps](fpga/README.md#recorded-audio-in-slot-18).

Python measures the normalized peak in 20 ms windows for the linear meter, mouth and VU. The linear meter rounds the peak to zero through seven LEDs. The display opens immediately and falls at most one level per window. Each four-byte frame carries its own bitmap, so audio timing, clip size and later-slot starts are unchanged. For custom animations see the [record layout](docs/info.md#flash-records).

### Maximum recording length

Each 256 KiB slot holds 65,536 four-byte records. Reserve one record at the end of the entire clip for the stop word. The encoder rounds the input duration up to a whole PWM frame.

| Contiguous space | 200 kHz | 100 kHz |
| --- | ---: | ---: |
| One slot | 0.327675 s | 0.655350 s |
| External Pmod, slots 1–63 | 20.643835 s | 41.287670 s |
| Arty onboard, slots 16–63, replacing both demos | 15.728635 s | 31.457270 s |
| Arty onboard, slots 18–63, keeping both demos | 15.073275 s | 30.146550 s |

### What the audio pin drives

| State | `uo_out[7]` or `uio_out[7]` in `0xAA` mode |
| --- | --- |
| Idle or score rest | Low |
| PWM minimum | Low for the frame |
| PWM silence | 50% duty |
| PWM maximum | High for the frame |

In `0xAC` mode no pin carries audio. In seven-segment mode the decimal point shares the audio pin, so it can glow during recorded silence. A change in average pin voltage between idle and PWM silence can cause a click at the start or end of playback.

**Custom recordings.** Duration 1 always selects PWM. Start at low volume.

## Verify a tapeout revision

The [project metadata](info.yaml) specifies one GF180 tile and a 16 MHz clock. The [physical design configuration](src/config.json) constrains the clock to 62.5 ns. The ASIC uses four logic files and a pinless artwork stub listed in `info.yaml`. The Arty MMCM, switch debounce and boot-flash guard live in the FPGA wrapper.

1. Check the [RTL regression](test/README.md), [GDS and precheck](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/workflows/gds.yaml) and [datasheet build](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/workflows/docs.yaml) for the **same commit**. Inspect `tt_submission/stats/metrics.csv` for utilization, setup and hold slack, and slew and capacitance violations across all corners.
2. Use [project 6783](https://app.tinytapeout.com/projects/6783) to [submit a passing revision](https://tinytapeout.com/guides/workshop/submit-your-design/). Pushing to GitHub alone does not update the shuttle.
3. After integration, compare the [GF26d shuttle commit record](https://github.com/TinyTapeout/tinytapeout-gf-26d/blob/main/projects/tt_um_tanyanquan_le_poisson_steve/commit_id.json) with the selected revision. On physical hardware, check Steve first, then both flash scores and a sustained 200 kHz recording through the actual Pmods.

At 8 MHz SPI the player captures MISO on the 16 MHz clock edge that drives SCK low. This gives **125 ns** from the previous falling-edge launch, including output and input paths, board traces, flash response and setup time. The next bit must arrive after the capture hold interval. The [delay sweep](test/README.md#what-the-rtl-tests-verify) checks digital behaviour. Physical setup and hold margins still require board and silicon validation.

## Silicon art

The 27 × 18 µm Metal4 fish sits between power straps just left of the tile center. Its lower-left corner is at (145.04, 70.56) µm. Its 126 pixels have no electrical connections. The placement halo is 2 µm on each side. The [macro LEF](macros/ttgf_le_poisson_steve_art.lef) blocks routing on Metal1 through Metal4 across the full rectangle to keep wires out of the picture. [Artwork generator](macros/draw_fish.py)

![Metal4 fish with feet swimming toward an eighth note](macros/fish.png)
