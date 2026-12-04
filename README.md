# Le Poisson Steve on Tiny Tapeout

**Experimental ST7735S aquarium.** This branch adds a 160×80 animated display, keeps all audio and flash modes, and trades the Metal4 artwork for on-screen seaweed and sand. See [wiring and simulation](fpga/AQUARIUM.md) and [ASIC reset selection](docs/info.md#experimental-aquarium-mode). Bench validation is pending. The submitted project is unchanged.

A one-tile GF180 music player with a **16 MHz clock** and one audio pin. Slot 0 plays the [eight-bar vocal melody](score/lead.txt) of Tomo’s *Le Poisson Steve* as square waves. The lead starts immediately on E4, holds D4 across bars 4 and 5, then stops after 16 seconds. For a live demo, play the backing track separately and cue the chip on the opening note.

An optional 16 MiB QSPI Pmod adds 63 starting addresses for scores and full-range PWM recordings. The player recognizes each record automatically. Both formats use the same project clock.

### Choose your Pmods

These eight layouts are designed for plug-in use. **Check LCD pin orientation, reset contact and physical clearance before connecting.** The hardware combinations still need bench testing. An arrow means the second module plugs into the first.

| Pmods available | Hold through reset release | OUTPUT | BIDIR |
| --- | --- | --- | --- |
| None | All off | Empty | Empty |
| Audio | All off | Audio | Empty |
| QSPI | All off | Empty | QSPI |
| Audio + QSPI | All off | Audio | QSPI |
| LCD | `0xAC` | LCD | Empty |
| LCD + QSPI | `0xAC` | LCD | QSPI |
| LCD + Audio | `0xAA` | LCD | Audio |
| LCD + Audio + QSPI | `0xAA` | LCD | Audio → QSPI |

For silent playback (`0xAC`), turn on only S3, S4, S6 and S8. For stacked audio (`0xAA`), use S2 instead of S3. Both drive LCD RESET# on outputs 6 and 7. With no QSPI, select slot 0 after reset for the built-in tune. Steve's mouth still follows the score without audio.

The original `0xA8` wiring (only S4, S6 and S8 on) keeps Audio on OUTPUT and optional QSPI directly on BIDIR. The LCD uses the Audio pass-through with RESET# on output 6 and may need jumpers. All other reset patterns select the seven-segment digit.

**Never connect QSPI directly to BIDIR in `0xAA` mode.** The [TT Audio Pmod](https://github.com/MichaelBell/tt-audio-pmod) pulls downstream bit 7 high to deselect PSRAM B. Power off before rewiring and [verify the LCD reset contact](fpga/AQUARIUM.md#wiring-with-the-power-disconnected). After reset, choose any slot and speed as usual.

[Pinout and record format](docs/info.md) · [Arty A7 guide](fpga/README.md) · [Simulation and WAV](test/README.md) · [GitHub Actions](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions)

## Hear Steve on the demo board

1. With power off, plug the Tiny Tapeout Audio Pmod into **OUTPUT**. Start at low volume. Leave **BIDIR** empty for slot 0.
2. Select `tt_um_tanyanquan_le_poisson_steve` and run the project at **16 MHz**. On an ETR board use manual inputs for the DIP switches. Leave the controller’s bidirectional drivers off. See the [ETR setup guide](https://tinytapeout.com/guides/get-started-demoboard-etr/).
3. Set all eight inputs low, pulse active-low reset, then raise `ui_in[0]`. The digit shows E. Leave start high to check that playback stops after one pass.
4. Lower start, set `ui_in[1]` high and raise start again. Steve now lasts 8 seconds at the same pitch. Reset stops playback on the next clock edge. A start held through reset needs a fresh low-to-high transition.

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

The Tiny Tapeout inputs and the Arty’s MuseLab switches use the same logical order. Set the slot and speed before the cue. Changes during playback take effect on the next cue.

| Tiny Tapeout | MuseLab | Function |
| --- | --- | --- |
| `ui_in[0]` | S1 | Rising edge starts one playback. A second cue while busy is ignored. |
| `ui_in[1]` | S2 | Low for normal score tempo or 100 kHz PWM. High for double tempo or 200 kHz PWM. |
| `ui_in[2]` through `ui_in[7]` | S3 through S8 | Add the enabled weights 1, 2, 4, 8, 16 and 32, respectively. |

| Content | Tiny Tapeout or Arty JD | Arty 100T onboard | Normal / fast |
| --- | --- | --- | --- |
| Steve, built in | 0 | 0 | 16 s / 8 s |
| Harbor Lights | 1 | 16 | 8 s / 4 s |
| Bubble Trail | 2 | 17 | 4 s / 2 s |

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

**Slots set the starting address only.** The player reads continuously across slot boundaries. End custom streams with `00 00 00 00`, as both encoders do. Without a stop, playback can run into another song or wrap to address zero on a flash that supports wraparound. On the Arty this could expose the boot data to playback even though the wrapper blocks direct cues into that region.

For first hardware tests, the [optional diagnostic library](score/diagnostics.md) includes a sustained A4, a display scale, timed rests, PWM patterns, a mixed stream and a jingle in slot 63. It replaces the entire **external** flash image. Use a scope with the speaker disconnected for slots 5 and 6.

## Write a square-wave score

Each line is one 4/4 bar containing 16 sixteenth-note ticks. `E4:4` is a quarter note, `R:2` an eighth rest and `~D4:14` a continuation of the preceding D4. A tie keeps the oscillator phase and the first spelling. This bar plays two enharmonic pairs.

```text
Db4:4 C#4:4 Bb4:4 A#4:4
```

The digit shows d, C, b, A. The pitch is identical within each pair. Save the example as `my-song.txt` and pack it for slot 5, or pack multiple files in slot order with a leading `-` for the built-in slot.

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

To change the built-in melody, edit [lead.txt](score/lead.txt), run `python3 score/generate_steve_rom.py` and rebuild the design. The generated ROM is fixed in silicon. External songs can be replaced after fabrication.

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

A 20-second 200 kHz recording uses 16,000,004 bytes including the stop word. It replaces slots 1–62 and leaves slot 63 free. A clip has no intermediate stops. Selecting a later occupied slot starts partway through the audio, advancing 327.68 ms per slot at 200 kHz. The default display is A, preserving existing clips byte for byte.

### Animate the seven-segment display

Build the player from this branch before using animated clips. Earlier hardware only understands the default `--display letter` format. Slot 0 and ordinary scores always show their note letters.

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

**Upgrading from older builds.** Repack millisecond-format scores or they will play 6.25 times too fast. Scores in 160 µs units remain compatible except for one-unit events matching a legacy PWM word or having bit 24 set. These decode as PWM. Lengthen such events before repacking. Re-encode older 50–100% recordings for the full 0–100% range. Start at low volume.

## Verify a tapeout revision

The [project metadata](info.yaml) specifies one GF180 tile and a 16 MHz clock. The [physical design configuration](src/config.json) constrains the clock to 62.5 ns. The ASIC uses the four Verilog files in `info.yaml` without the fish artwork macro. The Arty MMCM, switch debounce and boot-flash guard live in the FPGA wrapper.

1. Check the [RTL regression](test/README.md), [GDS and precheck](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/workflows/gds.yaml) and [datasheet build](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/workflows/docs.yaml) for the **same commit**. Inspect `tt_submission/stats/metrics.csv` for utilization, setup and hold slack, and slew and capacitance violations across all corners.
2. Use [project 6783](https://app.tinytapeout.com/projects/6783) to [submit a passing revision](https://tinytapeout.com/guides/workshop/submit-your-design/). Pushing to GitHub alone does not update the shuttle.
3. After integration, compare the [GF26d shuttle commit record](https://github.com/TinyTapeout/tinytapeout-gf-26d/blob/main/projects/tt_um_tanyanquan_le_poisson_steve/commit_id.json) with the selected revision. On physical hardware, check Steve first, then both flash scores and a sustained 200 kHz recording through the actual Pmods.

At 8 MHz SPI the player captures MISO on the 16 MHz clock edge that drives SCK low. This gives **125 ns** from the previous falling-edge launch, including output and input paths, board traces, flash response and setup time. The next bit must arrive after the capture hold interval. The [delay sweep](test/README.md#what-the-rtl-tests-verify) checks digital behaviour. Physical setup and hold margins still require board and silicon validation.

## Silicon art

The 27 × 18 µm Metal4 fish is omitted on this experimental branch. The original artwork is preserved here for reference. [Artwork generator](macros/draw_fish.py)

![Metal4 fish with feet swimming toward an eighth note](macros/fish.png)
