# Steve's aquarium on the Arty A7-100T

This experimental JTAG build uses JD for a MuseLab PMOD-TFTLCD v1.1. The display runs as soon as reset is released. Steve swims, blinks and opens his mouth when the player shows a nonblank note or animation mask. The mouth samples the seven display bits once per frame, so it can miss brief events. It does not measure loudness.

The [existing player](../src/flash_player.v) still reads the built-in tune or the Arty's onboard flash. The display runs independently of playback. An audio Pmod is optional. No external QSPI Pmod is needed. This JTAG target builds no flash image. The experimental ASIC now shares the display RTL. See the [ASIC reset selection](../docs/info.md). The submitted revision is unchanged.

## Connect only the display header

Disconnect power. Remove any QSPI Pmod from JD. Use jumpers to **J2 only** on the TFT board. Leave the entire J3 touch connector clear of the Arty, including adjacent Pmod ports. Check the square pin-1 pad, ground and 3V3 positions on the actual board before powering it. The MuseLab schematic numbers the second row in reverse order. **J2 pin 10 is opposite J2 pin 3** and corresponds to Arty JD9.

| Arty contact | FPGA pin | MuseLab J2 schematic pin | Function |
| --- | --- | --- | --- |
| JD1 | D4 | 1 | TFT_SPI_CS, active low |
| JD2 | D3 | 2 | TFT_SPI_MOSI |
| JD4 | F3 | 4 | TFT_SPI_CLK |
| JD9 | H2 | 10 | TFT_RS, 0 command and 1 data |
| JD5 / JD11 | GND | 5 / 8 | Ground |
| JD6 / JD12 | 3V3 | 6 / 7 | Module and backlight supply |

The schematic ties RESET high and leaves SDO unconnected. The FPGA cannot read the controller ID or detect a missing display. Verify the actual module revision and backlight current against the 3.3 V supply budget. Physical orientation, colors, power and reliable operation with jumper wires still need a bench test.

Leave the [MuseLab switch Pmod on JB](README.md). JA audio and JC LEDs can stay connected. With the switches off, load the following bitstream via **Program Device** in Vivado Hardware Manager. A power cycle restores the existing boot image.

```sh
vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab aquarium
# build/arty-flash-100T-muselab-aquarium/arty-100T.bit
```

- The first complete picture should arrive about 0.61 seconds after reset release. BTN1 restarts the player and LCD initialization.
- Raise S1 alone for the built-in eight bars. Lower S1 before changing songs or cueing again.
- If the onboard flash already contains the 200 kHz bubble recording starting at slot 24, set S2, S6 and S7, then raise S1. This build supplies no recording and writes no flash.

## Check the serial output

Run from the repository root with Icarus Verilog. The default test checks two complete frames. The longer run captures a full swim cycle with synthetic alternating mouth states. The optional Python preview needs Pillow.

```sh
mkdir -p build
iverilog -g2012 -s test_aquarium -o build/test_aquarium src/aquarium.v fpga/test_aquarium.v
vvp build/test_aquarium
vvp build/test_aquarium +dump +frames=32
python fpga/preview_aquarium.py
# build/aquarium.gif

iverilog -g2012 -DARTY_ONBOARD_FLASH -DARTY_AQUARIUM -s test_arty_onboard -o build/test_combined fpga/test_arty_onboard.v fpga/test_arty_pmods.v fpga/arty_top.v src/aquarium.v src/flash_player.v src/steve_rom.v
vvp build/test_combined
```

The [controller](../src/aquarium.v) uses the player's 16 MHz enable to drive 8 MHz SPI mode 0. Three blank scans provide 153.6 ms each at power-up, after software reset and after sleep-out. The [ILI9341](https://www.olimex.com/Products/ARM/ST/STM32-LCD/resources/ILI9341.pdf) stores the image. Verilog generates one RGB565 pixel at a time from 8×8 blocks. A 320×240 frame takes 1,228,800 data bits plus an 8-bit RAMWR command, about 6.51 frames/s. The GIF reconstructs SPI bytes in write order. It cannot model panel scanning, tearing, hardware rotation or color order.

## What would fit on GF180?

The [original area harness](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/tree/295d65b/fpga) exposes four extra outputs for synthesis only. It keeps the LCD logic observable and ties its enable high for a 16 MHz ASIC clock. It does not solve pin sharing with an external flash module. Reproduce at commit `295d65b` from the repository root with a local copy of the GF180MCU 7-track library, Yosys and ABC.

```sh
python fpga/measure_aquarium.py build/gf180mcu_fd_sc_mcu7t5v0__tt_025C_3v30.lib --yosys yowasp-yosys
```

| Yosys 0.71, typical 3.30 V, 25 °C | Mapped logic | Change from player |
| --- | ---: | ---: |
| Existing player | 20,492 µm² | — |
| Player and aquarium | 30,834 µm² | +50.5% |
| Built-in song only and aquarium, slot fixed to 0 | 24,084 µm² | +17.5% |

The last row lets synthesis remove unused logic. It is a separate measurement, with no change to the FPGA's song choices. Small differences between synthesis runs are normal. These numbers exclude the 486 µm² fish artwork, physical cells and routing overhead. The [existing single-tile layout](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/runs/47360096698) used 65.4% of a 51,967 µm² core after implementation. On this branch the same command measures just the integrated ASIC top. These historical estimates predate the experimental ASIC integration. The branch now builds the full player and one display with a reset-selected output mux.

## One-tile physical results

This branch omits the pinless Metal4 artwork. The animated LCD fish, QSPI playback, PWM, built-in ROM, seven-segment option and 16 MHz target remain. Every row used a 1×1 GF180 tile. The counts below are failing pins in the worst slew corner, including both drivers and receivers.

| Run | Change | Utilization | Failing pins | Worst slew |
| --- | --- | ---: | ---: | ---: |
| [416d84e](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/runs/47387742791) | Remove physical artwork | 89.17% | 61 | 6.029 ns |
| [09c2903](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/runs/47389477336) | Smaller clock buffers and 160 µm signal repair | 85.73% | 3 | 3.689 ns |
| [58c4d74](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/runs/47390761637) | Increase repair margin to 40% | 90.05% | 37 | 7.977 ns |
| [d8bfde9](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/runs/47391814882) | Restore 35% margin and exclude minimum-drive OAI211 | 87.09% | 78 | 7.266 ns |
| [d735e9c](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/runs/47392958520) | Restore original cell set and use 30% margin | 83.69% | 3 | 3.408 ns |
| [9d181c1](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/runs/47394258589) | Shorten repair threshold to 110 µm | 84.60% | 3 | 3.097 ns |

The [100 µm trial](https://github.com/tanyanquan/tt-yqs-tiny-tapeout/actions/runs/47395503419) increased the worst-corner count to six. The branch restores the 110 µm settings. These thresholds guide the router. The final maximum slew limit stays at 3 ns throughout.

At 110 µm the layout had zero routing DRC and LVS errors, with +8.265 ns setup slack and +0.446 ns hold slack. One net from `_2237_/ZN` to `_2238_/A2` and `_2314_/C` transitioned in 3.096661 ns in the max-RC, slow, 125 °C, 3.00 V corner. Cell names are specific to this build. The routed logic passed local Yosys equivalence including a negative control. The failing electrical check blocked the normal downstream precheck, gate-level test and CI equivalence jobs. Do not submit this layout.
