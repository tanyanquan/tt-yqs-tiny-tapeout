`default_nettype none
`timescale 1ns / 1ps

/* This testbench just instantiates the module and makes some convenient wires
   that can be driven / tested by the cocotb test.py.
*/
module tb ();

  // Keep the full-length trace small by recording only the external pins
  // of interest. The free-running clock advances in the simulator.
  initial begin
    $dumpfile("tb.fst");
    $dumpvars(0, tb.rst_n, tb.ui_in, tb.uo_out, tb.uio_oe, tb.uio_out, tb.uio_in);
  end

  // Wire up the inputs and outputs:
  reg clk = 1'b0;
  always #500 clk = ~clk;  // 1 MHz
  reg rst_n;
  reg ena;
  reg [7:0] ui_in;
  reg [7:0] uio_in;
  wire [7:0] uo_out;
  // Observe just the audio bit even when the seven display pins also change.
  wire audio_pin = uo_out[7];
  // Capture one settled pin sample per microsecond in Verilog. Streaming
  // here avoids millions of Python callbacks and a large list of PDM edges.
  reg capture = 0;
  integer stream;
  always @(posedge capture) begin
    stream = $fopen("output/eight-bars.pdm", "wb");
    if (!stream) $fatal(1, "Cannot open audio capture");
  end
  always @(negedge clk)
    if (capture) $fwrite(stream, "%b", audio_pin);
  always @(negedge capture)
    if (stream) $fclose(stream);

  wire [7:0] uio_out;
  wire [1:0] flash_control = {uio_out[0], uio_out[3]};
  wire [7:0] uio_oe;
`ifdef GL_TEST
  wire VPWR = 1'b1;
  wire VGND = 1'b0;
`endif

  tt_um_tanyanquan_le_poisson_steve user_project (

      // Include power ports for the Gate Level test:
`ifdef GL_TEST
      .VPWR(VPWR),
      .VGND(VGND),
`endif

      .ui_in  (ui_in),    // Dedicated inputs
      .uo_out (uo_out),   // Dedicated outputs
      .uio_in (uio_in),   // IOs: Input path
      .uio_out(uio_out),  // IOs: Output path
      .uio_oe (uio_oe),   // IOs: Enable path (active high: 0=input, 1=output)
      .ena    (ena),      // enable - goes high when design is selected
      .clk    (clk),      // clock
      .rst_n  (rst_n)     // not reset
  );

endmodule
