// SPDX-License-Identifier: Apache-2.0

`default_nettype none

module tt_um_le_poisson_steve (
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

  melody_core player (
      .clk(clk), .rst_n(rst_n), .ce(1'b1),
      .start(start_sync), .double_speed(ui_in[1]),
      .transpose_magnitude(ui_in[5:2]), .transpose_down(ui_in[6]),
      .show_transpose(ui_in[7]),
      .segments(segments), .audio(audio)
  );

  assign uo_out  = {audio, segments};
  assign uio_out = 8'b0;
  assign uio_oe  = 8'b0;
  wire _unused = &{ena, uio_in, 1'b0};

endmodule
