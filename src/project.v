// SPDX-License-Identifier: Apache-2.0

`default_nettype none

module tt_um_tanyanquan_le_poisson_steve (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  wire audio;
  wire [6:0] segments;
  // Only the first stage samples the asynchronous start switch.
  (* ASYNC_REG = "TRUE" *) reg start_meta, start_sync;
  always @(posedge clk) begin
      start_meta <= ui_in[0];
      if (!rst_n)
          start_sync <= 1'b1;  // A cue held through reset must first be released.
      else
          start_sync <= start_meta;
  end

  (* keep *) ttgf_le_poisson_steve_art fish_art ();

  wire flash_cs_n, flash_clk, flash_mosi;
  flash_player player (
      .clk(clk), .rst_n(rst_n), .ce(1'b1),
      .start(start_sync), .song(ui_in[7:2]), .double_speed(ui_in[1]),
      .cs_n(flash_cs_n), .sclk(flash_clk), .mosi(flash_mosi), .miso(uio_in[2]),
      .segments(segments), .audio(audio)
  );

  // Sample a switch pattern only in reset. All 64 slots remain selectable.
  // {dual_reset, lcd_with_audio}: 00 digit, 01 A8, 11 AA, 10 AC.
  reg dual_reset, lcd_with_audio;
  always @(posedge clk)
      if (!rst_n) begin
          lcd_with_audio <= (ui_in & 8'hfd) == 8'ha8;
          dual_reset <= (ui_in == 8'haa) || (ui_in == 8'hac);
      end
  wire aquarium_mode = dual_reset || lcd_with_audio;
  wire stacked_audio = dual_reset && lcd_with_audio;

  wire tft_rst_n, tft_dc, tft_sck, tft_mosi, tft_cs_n;
  aquarium display (
      .clk(clk), .ce(1'b1), .rst_n(rst_n && aquarium_mode),
      .singing(|segments), .tft_rst_n(tft_rst_n), .tft_dc(tft_dc), .tft_sck(tft_sck),
      .tft_mosi(tft_mosi), .tft_cs_n(tft_cs_n)
  );
  // With Audio on BIDIR, its downstream pull-up deselects RAM B.
  // AA and AC drive both candidate LCD reset contacts. AC keeps audio
  // internal so that the LCD and flash can each use their own header.
  assign uo_out = {dual_reset ? tft_rst_n : audio,
                   aquarium_mode ? {tft_rst_n, 2'b00, tft_sck, tft_dc, tft_mosi, tft_cs_n} : segments};
  // With direct QSPI both PSRAM chip selects must stay high.
  assign uio_out = {stacked_audio ? audio : 1'b1, 3'b111, flash_clk, 1'b0, flash_mosi, flash_cs_n};
  assign uio_oe  = ena ? 8'hfb : 8'h00;
  wire _unused = &{uio_in[7:3], uio_in[1:0], 1'b0};

endmodule
