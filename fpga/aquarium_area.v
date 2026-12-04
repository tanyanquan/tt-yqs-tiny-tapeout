// Synthesis estimate only. Extra ports keep the whole display observable.
// This is not a TT pin assignment. Never drive /WP or /HOLD with TFT data.
module aquarium_area #(parameter ROM_ONLY = 0) (
    input wire [7:0] ui_in, uio_in,
    input wire ena, clk, rst_n,
    output wire [7:0] uo_out, uio_out, uio_oe,
    output wire tft_cs_n, tft_sck, tft_mosi, tft_dc
);
    tt_um_tanyanquan_le_poisson_steve player (
        .ui_in(ROM_ONLY ? {6'b0,ui_in[1:0]} : ui_in), .uo_out(uo_out),
        .uio_in(ROM_ONLY ? 8'b0 : uio_in), .uio_out(uio_out), .uio_oe(uio_oe),
        .ena(ena), .clk(clk), .rst_n(rst_n)
    );
    aquarium display (
        .clk(clk), .ce(1'b1), .rst_n(rst_n), .singing(|uo_out[6:0]),
        .tft_cs_n(tft_cs_n), .tft_sck(tft_sck),
        .tft_mosi(tft_mosi), .tft_dc(tft_dc)
    );
endmodule
