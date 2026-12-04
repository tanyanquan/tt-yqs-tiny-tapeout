# Steve on the MuseLab 0.96-inch ST7735S

This branch uses 160×80 RGB565 pixels, a 40×20 grid of 4×4 blocks and two rising bubbles. The three water colors, kelp and two sand bands are generated in logic. This branch omits the silicon artwork macro. It keeps the same audio player, on-chip score, external songs and seven-segment option. The display stores the image. The circuit computes just the color bit due on MOSI. At 4 MHz a frame takes (160 × 80 × 16 + 8) / 4,000,000 = 51.202 ms. Steve glides one pixel per refresh with a one-frame pause at each turn. He faces right for frames 0–63 and left for frames 64–127. Only Steve turns, so the kelp and sand stay put. A 128-frame round trip takes 6.55 seconds. He bobs by up to three pixels over 1.64 seconds and flicks his tail every four frames. Steve samples the seven display bits once per frame to open his mouth.

## Wiring with the power disconnected

Use short individual jumpers until the exact module revision and orientation have been checked. The two J2 connectors below belong to different boards with different numbering conventions. Identify the LCD reset contact with a continuity test to **LCD J1 pin 6**. The [LCD schematic](https://github.com/wuxx/icesugar/blob/master/schematic/pmod-lcd-0.96-v1.0.pdf) shows it opposite SCK, but the [reference constraints](https://github.com/wuxx/icesugar/blob/master/src/basic/verilog/pmod-lcd-0.96/top.pcf) say Pmod position 9, opposite D/C. Confirm pin orientation, supply voltage and physical clearance before plugging in the LCD. Direct fit remains unverified.

| Signal | TT output | TT Audio v1.0 J2 downstream | Arty JD | LCD J2 schematic label |
| --- | --- | --- | --- | --- |
| CS# | 0 | 1 | JD1 (D4) | 12 |
| MOSI | 1 | 2 | JD2 (D3) | 11 |
| D/C | 2 | 3 | JD3 (F4) | 10 |
| SCK | 3 | 4 | JD4 (F3) | 9 |
| RESET# | 6 | 9 | JD9 (H2) | 4, verify on module |
| Ground | GND | 5 or 11 | JD5 or JD11 | 5 or 8 |
| Supply | 3V3 | 6 or 12 | JD6 or JD12 | 6 or 7 |

**Tiny Tapeout, original aquarium (`0xA8`)** — Hold only S4, S6 and S8 high through reset release. Plug the Audio Pmod into OUTPUT for audio on bit 7. J2 forwards outputs 0–6 and pulls position 10 high through R4 (1 kΩ). Leave J2 pin 10 disconnected. If the LCD expects reset there, a direct stack cannot pulse reset. Use the table above to route reset separately. No passive splitter is needed when the pass-through header is populated. Verify backlight current and supply capacity. The flash module stays on the bidirectional port.

**Tiny Tapeout, stacked aquarium (`0xAA`)** — Hold only S2, S4, S6 and S8 high through reset release. Connect the LCD directly to OUTPUT using the TT output column above. RESET# is duplicated on outputs 6 and 7 (Pmod pins 9 and 10). If using jumpers, use just one of the two reset outputs. Plug the [TT Audio Pmod](https://github.com/MichaelBell/tt-audio-pmod) into BIDIR and optional QSPI into its downstream header. The chip holds `uio[6:4]` high and drives audio on `uio[7]`. The Audio Pmod pulls downstream bit 7 high to deselect PSRAM B. **Never plug QSPI directly into BIDIR in this mode.**

**Tiny Tapeout, silent aquarium (`0xAC`)** — Hold only S3, S4, S6 and S8 high through reset release. Connect the LCD to OUTPUT as in `0xAA`. Leave BIDIR empty or plug QSPI directly into it. The chip keeps `uio[7:4]` high and duplicates RESET# on outputs 6 and 7. No Audio Pmod is needed. Steve's mouth still follows the music, and no audio reaches the pins.

After [reset release](../docs/info.md#experimental-aquarium-mode), choose the slot and speed as usual. Use slot 0 without flash. Every other reset pattern, including zero, selects the seven-segment digit. Power off before restoring the Audio Pmod to OUTPUT and optional QSPI directly to BIDIR for that mode.

**Arty A7-100T** — This JTAG-only target always enables the LCD. Keep the MuseLab switches on JB, optional speaker on JA and LEDs on JC. Remove any external QSPI Pmod from JD. Slots 16–63 read the onboard flash. BTN1 resets both controller and player. With all DIP switches off, raise S1 for the on-chip tune. For a previously installed 200 kHz recording in slot 24, lower S1, set S2, S6 and S7, then raise S1. No image or recording is written to flash by this build.

```sh
vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab aquarium
# build/arty-flash-100T-muselab-st7735/arty-100T.bit
```

## Startup and hardware limitations

The controller holds hardware reset low for 51.2 ms. Blank scans give 153.6 ms after release, software reset and sleep-out. It sets 16-bit color, MADCTL 0x78, inversion and display on, then columns 1–160 and rows 26–105. After another pause it issues RAMWR before each frame. Expect a first complete picture after 0.72 seconds. This is a minimal bring-up sequence. It omits the [reference](https://github.com/wuxx/icesugar/blob/master/src/basic/verilog/pmod-lcd-0.96/gen_init_hex.py) frame-rate, power and gamma tables. Verify panel startup, colors, offsets, rotation, contrast and backlight on hardware. The write-only interface cannot detect a missing panel.

## Check the serial output

Run from the repository root with Icarus Verilog. The default test checks two complete frames. The longer run captures a full swim cycle with synthetic alternating mouth states. The optional Python preview needs Pillow.

```sh
mkdir -p build
iverilog -g2012 -s test_aquarium -o build/test_aquarium src/aquarium.v fpga/test_aquarium.v
vvp build/test_aquarium
vvp build/test_aquarium +dump +frames=128
python fpga/preview_aquarium.py
# build/aquarium.gif

iverilog -g2012 -DARTY_ONBOARD_FLASH -DARTY_AQUARIUM -s test_arty_onboard -o build/test_combined fpga/test_arty_onboard.v fpga/test_arty_pmods.v fpga/arty_top.v src/aquarium.v src/flash_player.v src/steve_rom.v
vvp build/test_combined
```
