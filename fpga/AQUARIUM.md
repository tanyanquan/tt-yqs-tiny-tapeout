# Steve on the MuseLab 0.96-inch ST7735S

The 160×80 LCD stores the picture. The circuit generates one RGB565 bit at a time on a 40×20 grid of 4×4 blocks, including the water, sand, kelp and bubbles. At 4 MHz SPI a frame takes (160 × 80 × 16 + 8) / 4,000,000 = 51.202 ms. Steve glides one pixel per refresh, pauses for one frame at each end and turns to face his direction of travel. A 128-frame round trip takes 6.55 seconds. Each frame samples the seven display bits. Any lit segment opens his mouth.

## Wiring with the power disconnected

Fit the LCD directly to both rows of JD on the Arty A7-100T. Remove any QSPI module from JD first. Check that 3V3 and ground line up and that the board clears its neighbors. On the Tiny Tapeout demo board, use the [Pmod configuration table](../README.md#choose-your-pmods).

**Identify RESET# by its position opposite SCK.** The [LCD schematic](https://github.com/wuxx/icesugar/blob/master/schematic/pmod-lcd-0.96-v1.0.pdf) labels this contact J2 pin 4. The [MuseLab reference](https://github.com/wuxx/icesugar/blob/master/src/basic/verilog/pmod-lcd-0.96/top.pcf) uses FPGA pin 23, which the [iCESugar schematic](https://github.com/wuxx/icesugar/blob/master/schematic/iCESugar-v1.5.pdf) maps to PMOD3-9. The same physical position is [Digilent JD10](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc). The table uses the numbering printed in each manufacturer's schematic.

| Signal or position | TT OUTPUT bit | TT Audio v1.0 downstream J2 | Arty JD | MuseLab LCD J2 |
| --- | --- | --- | --- | --- |
| CS# | 0 | 1 | JD1 (D4) | 12 |
| MOSI | 1 | 2 | JD2 (D3) | 11 |
| D/C | 2 | 3 | JD3 (F4) | 10 |
| SCK | 3 | 4 | JD4 (F3) | 9 |
| Opposite D/C | 6 | 9 | JD9 (H2) | 3, unused on v1.0 |
| RESET# opposite SCK | 7 in `0xAA` and `0xAC` | 10, pulled high | JD10 (G2) | 4 |
| Ground | GND | 5 or 11 | JD5 or JD11 | 5 or 8 |
| Supply | 3V3 | 6 or 12 | JD6 or JD12 | 6 or 7 |

The Arty aquarium target duplicates RESET# on JD9 and JD10. The Tiny Tapeout direct-LCD modes do the same on outputs 6 and 7. On a different LCD revision, check both contacts before applying power. If using jumpers, connect only one reset output to the panel. Never wire the two outputs together.

## Arty A7-100T listening test

This JTAG target always enables the aquarium. No Tiny Tapeout mode pattern is needed. Fit the MuseLab switches to JB, optional audio to JA and LEDs to JC. The player uses the built-in tune in slot 0 and the [onboard flash](README.md#arty-a7-100t-onboard-flash) in slots 16–63. Slots 1–15 are reserved.

```sh
vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab aquarium
# build/arty-flash-100T-muselab-st7735/arty-100T.bit
```

1. Turn S1–S8 off. [Program the bitstream over JTAG](README.md#try-it-over-jtag). This leaves flash untouched.
2. Steve should start swimming automatically. Tap BTN1 to reset the panel controller and player. Allow about a second for a fresh picture.
3. Raise only S1. Steve sings for 16 seconds. Keep S1 high and he swims with his mouth closed for 5.18096 seconds before singing again. Lower S1 during the melody for one pass, or during the rest to end it early. Allow for the Arty’s 10 ms switch debounce plus 10.24 ms of stable low at the player after the melody. Turn on S2 for double tempo on the next pass.

## Tiny Tapeout header options

Hold just the listed switches on through [reset release](../docs/info.md#aquarium-mode). Then clear the switches, choose a slot and speed, and raise S1. Use slot 0 without flash. Every other reset pattern selects the seven-segment digit.

| Mode | Switches | OUTPUT | BIDIR |
| --- | --- | --- | --- |
| Silent aquarium `0xAC` | S3, S4, S6, S8 | LCD | Optional direct QSPI |
| Stacked audio `0xAA` | S2, S4, S6, S8 | LCD | TT Audio, optional QSPI downstream |
| Audio on OUTPUT `0xA8` | S4, S6, S8 | TT Audio, LCD downstream | Optional direct QSPI |

**Never plug an unmodified QSPI Pmod directly into BIDIR in `0xAA` mode.** Audio on bit 7 would toggle the chip select for PSRAM B. The [TT Audio Pmod](https://github.com/MichaelBell/tt-audio-pmod) passes bits 0–6 through and pulls the downstream bit 7 high with a 1 kΩ resistor. In `0xAC` and `0xA8`, both PSRAM selects stay high on BIDIR.

In `0xA8`, the same pull-up holds the LCD reset contact high on the published MuseLab board. The display still receives a software reset. If startup is unreliable, power off and use `0xAA` with the LCD directly on OUTPUT. Alternatively, isolate the panel's reset contact from the pass-through and route output 6 to it with a jumper.

### Optional CS2 disconnect

Steve only reads flash. If you dedicate a QSPI Pmod to Steve, you can isolate PSRAM B so an accidental `0xAA` reset cannot select it. That pattern is also slot 42 at double speed with S1 off. With an unmodified module directly on BIDIR, a low audio level can select RAM B during flash reads and both chips may drive MISO.

1. Disconnect power and remove the QSPI Pmod. Match the board revision and underside links to the [designer's instructions](https://github.com/mole99/qspi-pmod#pinout). If you cannot positively identify CS2, keep the module intact and use the standard wiring.
2. Cut only the designated **CS2** link for **PSRAM B** (`uio[7]`, physical Pmod pin 10). Leave CS0 (flash) and CS1 (PSRAM A) intact. The board's pull-up holds the memory side of CS2 inactive.
3. With the module still unpowered, check that the two sides of the cut no longer have direct continuity. Check adjacent traces for damage before reconnecting. Label the module so other users know RAM B is unavailable.

The modification affects this module in every project until the link is repaired. It does not add a speaker, change the reset patterns or detect miswiring. For an LCD and direct flash without audio, use `0xAC` on an intact board. We have not bench-tested the cut.

## Startup and test evidence

The controller asserts hardware reset for 51.2 ms where routed. It allows 153.6 ms each after release, software reset and sleep-out. It selects 16-bit color, MADCTL 0x78, inversion and display on, then columns 1–160 and rows 26–105. It sends RAMWR before each frame. The first complete picture takes about 0.72 seconds. This sequence omits the [reference](https://github.com/wuxx/icesugar/blob/master/src/basic/verilog/pmod-lcd-0.96/gen_init_hex.py) frame-rate, power and gamma tables.

| Check | Result |
| --- | --- |
| Arty A7-100T, LCD directly on JD, dual reset | Picture, swimming, turns and singing worked with the shared aquarium RTL. |
| Temporary JD10-high build after a power cycle | Steve appeared after JTAG loading and restarted after BTN1. JD9 still pulsed. The FPGA drove JD10 high only after configuration. |
| Arty A7-100T, temporary mode selector test | The actual Tiny Tapeout top ran at 16 MHz with slot 0. Normal mode gave audio and note LEDs. After clearing the switches and cueing S1, both `0xAA` and `0xA8` gave swimming and audible singing. In `0xAC` the mouth moved silently. |
| Simulated display stream | All 128 frames matched the expected motion and scenery. The mouth test uses a synthetic rhythm. |
| Tiny Tapeout wrapper | Simulation checked all 256 reset patterns. RTL and gate-level tests covered all three aquarium modes. |

The mode test used a separate JTAG adapter to emulate the cable choices. It used the JB switches and BTN1, routed the selected audio pin to JA and drove the LCD on JD. It did not read flash. In aquarium modes the adapter showed the latched reset pattern on the JC LEDs for diagnosis. That pattern is specific to the test. The standard Arty aquarium build can show the note mask on its separate JC header. The chip uses the digit pins for the LCD and only uses the internal mask to animate the mouth in these modes.

The JD10-high experiment emulates the downstream logic level. It leaves the LCD's power-up voltage ramp and the actual TT Audio pull-up untested. Both TT Audio stacks, demo-board clearance and operation on fabricated silicon still need physical checks. The LCD interface is write-only, so the player cannot detect a missing panel.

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
