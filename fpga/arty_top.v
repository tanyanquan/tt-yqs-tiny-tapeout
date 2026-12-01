`default_nettype none
module arty_top #(
    parameter USE_DIP_PMOD = 0,
    parameter MUSELAB_PMODS = 0
) (
    input  wire       clk100,
    input  wire [3:0] btn,
    input  wire [3:0] sw,
    input  wire [7:0] jb,
    output wire       ja7_audio,
    output wire [7:0] jc,
    inout  wire [7:0] jd
);
    // BTN1 starts asserted at configuration until two oscillator edges pass.
    (* ASYNC_REG = "TRUE" *) reg [3:0] btn_meta = 4'b0010, btn_sync = 4'b0010;
    (* ASYNC_REG = "TRUE" *) reg [3:0] sw_meta = 4'b0000, sw_sync = 4'b0000;
    (* ASYNC_REG = "TRUE" *) reg [7:0] dip_meta = 0, dip_sync = 0;
    // MuseLab S1-S4 occupy JB7-JB10 and S5-S8 occupy JB1-JB4.
    wire [7:0] dip_inputs = MUSELAB_PMODS ? {jb[3:0], jb[7:4]} : jb;
    always @(posedge clk100) begin
        dip_meta <= dip_inputs;
        dip_sync <= dip_meta;
        btn_meta <= btn;
        btn_sync <= btn_meta;
        sw_meta  <= sw;
        sw_sync  <= sw_meta;
    end

    wire rst_n = ~btn_sync[1];
    reg [6:0] clock_count;
    wire ce = (clock_count == 7'd99);
    always @(posedge clk100) begin
        if (!rst_n || ce)
            clock_count <= 7'd0;
        else
            clock_count <= clock_count + 1'b1;
    end

    wire cue = USE_DIP_PMOD ? dip_sync[0] : btn_sync[0];
    // Require a stable release and then a stable press (10 ms each after reset).
    reg [13:0] cue_count;
    reg stable_cue;
    always @(posedge clk100) begin
        if (!rst_n) begin
            cue_count <= 0;
            stable_cue <= 1'b1;
        end else if (ce) begin
            if (cue == stable_cue)
                cue_count <= 0;
            else if (cue_count == 14'd9999) begin
                cue_count <= 0;
                stable_cue <= cue;
            end else
                cue_count <= cue_count + 1'b1;
        end
    end

    wire [5:0] song = USE_DIP_PMOD ? dip_sync[7:2] : {2'b00, sw_sync};
    wire double_speed = USE_DIP_PMOD ? dip_sync[1] : btn_sync[2];
    // Flash changes MISO on the falling serial clock edge. Two fabric clocks
    // are 20 ns, well inside the 1 us to the next sampling edge.
    (* ASYNC_REG = "TRUE" *) reg miso_meta, miso_sync;
    always @(posedge clk100) begin
        miso_meta <= jd[2];
        miso_sync <= miso_meta;
    end
    wire cs_n, mosi, sclk;
    assign jd = {4'b1111, sclk, 1'bz, mosi, cs_n};

    wire [6:0] segments;
    wire [7:0] led_on = {ja7_audio, segments};
    // MuseLab D0-D3 occupy JC7-JC10. All eight LEDs light on a low pin.
    assign jc = MUSELAB_PMODS ? ~{led_on[3:0], led_on[7:4]} : led_on;

    flash_player player (
        .clk(clk100), .rst_n(rst_n), .ce(ce),
        .start(stable_cue), .song(song), .double_speed(double_speed),
        .miso(miso_sync), .mosi(mosi), .sclk(sclk), .cs_n(cs_n),
        .audio(ja7_audio), .segments(segments)
    );
endmodule
`default_nettype wire
