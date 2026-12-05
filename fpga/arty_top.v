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
`ifdef ARTY_AQUARIUM
    output wire       tft_cs_n,
    output wire       tft_mosi,
    output wire       tft_sck,
    output wire       tft_dc,
    output wire       tft_rst_n,
    output wire       tft_rst_alt_n,
`endif
`ifdef ARTY_ONBOARD_FLASH
    output wire       qspi_cs,
    inout  wire [3:0] qspi_dq
`else
    inout  wire [7:0] jd
`endif
);
    // One 80 MHz fabric domain from the 100 MHz oscillator. The 800 MHz
    // MMCM VCO and divide-by-five enable give evenly spaced 62.5 ns ticks.
    wire clk80, clk_raw, feedback, feedback_buf, locked;
    MMCME2_BASE #(
        .CLKIN1_PERIOD(10.0), .DIVCLK_DIVIDE(1),
        .CLKFBOUT_MULT_F(8.0), .CLKOUT0_DIVIDE_F(10.0)
    ) mmcm (
        .CLKIN1(clk100), .CLKFBIN(feedback_buf), .CLKFBOUT(feedback),
        .CLKOUT0(clk_raw), .LOCKED(locked), .RST(1'b0), .PWRDWN(1'b0)
    );
    BUFG fb_buf (.I(feedback), .O(feedback_buf));
    BUFG fabric_buf (.I(clk_raw), .O(clk80));

    // Start in reset and synchronize its release after MMCM lock.
    (* ASYNC_REG = "TRUE" *) reg [3:0] btn_meta = 4'b0010, btn_sync = 4'b0010;
    (* ASYNC_REG = "TRUE" *) reg [3:0] sw_meta = 4'b0000, sw_sync = 4'b0000;
    (* ASYNC_REG = "TRUE" *) reg [7:0] dip_meta = 0, dip_sync = 0;
    // MuseLab S1-S4 occupy JB7-JB10 and S5-S8 occupy JB1-JB4.
    wire [7:0] dip_inputs = MUSELAB_PMODS ? {jb[3:0], jb[7:4]} : jb;
    always @(posedge clk80) begin
        dip_meta <= dip_inputs;
        dip_sync <= dip_meta;
        btn_meta <= {btn[3:2], btn[1] | !locked, btn[0]};
        btn_sync <= btn_meta;
        sw_meta  <= sw;
        sw_sync  <= sw_meta;
    end

    wire rst_n = ~btn_sync[1];
    reg [2:0] clock_count;
    wire ce = (clock_count == 3'd4);
    always @(posedge clk80) begin
        if (!rst_n || ce)
            clock_count <= 3'd0;
        else
            clock_count <= clock_count + 1'b1;
    end

    wire cue = USE_DIP_PMOD ? dip_sync[0] : btn_sync[0];
    // Require a stable release and then a stable press (10 ms each after reset).
    reg [17:0] cue_count;
    reg stable_cue;
    always @(posedge clk80) begin
        if (!rst_n) begin
            cue_count <= 0;
            stable_cue <= 1'b1;
        end else if (ce) begin
            if (cue == stable_cue)
                cue_count <= 0;
            else if (cue_count == 18'd159999) begin
                cue_count <= 0;
                stable_cue <= cue;
            end else
                cue_count <= cue_count + 1'b1;
        end
    end

    wire [5:0] song = USE_DIP_PMOD ? dip_sync[7:2] : {2'b00, sw_sync};
    wire double_speed = USE_DIP_PMOD ? dip_sync[1] : btn_sync[2];
    wire cs_n, mosi, sclk;
`ifdef ARTY_ONBOARD_FLASH
    // Pass the debounced level through for repeats. A reserved selection
    // consumes the rest of this press, including any pending repeat.
    reg [3:0] startup_edges = 0;
    wire flash_ready = startup_edges[3];
    wire playable = (song == 0) || (song >= 16);
    reg cue_blocked;
    always @(posedge clk80) begin
        if (!rst_n)
            cue_blocked <= 1'b1;
        else if (ce) begin
            if (!stable_cue)
                cue_blocked <= 1'b0;
            else if (!playable || !flash_ready)
                cue_blocked <= 1'b1;
        end
    end
    wire start = stable_cue && !cue_blocked && playable && flash_ready;
    wire miso = qspi_dq[1];
    assign qspi_dq = {2'b11, 1'bz, mosi};
    assign qspi_cs = !flash_ready || cs_n;

    // UG470: the first three USRCCLKO cycles after EOS switch the CCLK
    // source. Supply four complete cycles with CS high before accepting cues.
    wire eos;
    (* ASYNC_REG = "TRUE" *) reg [1:0] eos_sync = 0;
    always @(posedge clk80) begin
        eos_sync <= {eos_sync[0], eos};
        if (eos_sync[1] && ce && !flash_ready)
            startup_edges <= startup_edges + 1'b1;
    end
    STARTUPE2 startup (
        .EOS(eos), .CFGCLK(), .CFGMCLK(), .PREQ(),
        .CLK(1'b0), .GSR(1'b0), .GTS(1'b0), .KEYCLEARB(1'b1),
        .PACK(1'b0), .USRCCLKO(flash_ready ? sclk : startup_edges[0]),
        .USRCCLKTS(1'b0), .USRDONEO(1'b1), .USRDONETS(1'b1)
    );
`else
    wire start = stable_cue;
    wire miso = jd[2];
    assign jd = {4'b1111, sclk, 1'bz, mosi, cs_n};
`endif

    // Flash changes MISO on the falling serial clock edge. Two fabric clocks
    // take 25 ns of the 125 ns available before the next sampling edge.
    (* ASYNC_REG = "TRUE" *) reg miso_meta, miso_sync;
    always @(posedge clk80) begin
        miso_meta <= miso;
        miso_sync <= miso_meta;
    end

    wire [6:0] segments;
    wire [7:0] led_on = {ja7_audio, segments};
    // MuseLab D0-D3 occupy JC7-JC10. All eight LEDs light on a low pin.
    assign jc = MUSELAB_PMODS ? ~{led_on[3:0], led_on[7:4]} : led_on;

`ifdef ARTY_AQUARIUM
    assign tft_rst_alt_n = tft_rst_n;
    aquarium display (
        .clk(clk80), .ce(ce), .rst_n(rst_n), .singing(|segments),
        .tft_cs_n(tft_cs_n), .tft_mosi(tft_mosi),
        .tft_sck(tft_sck), .tft_dc(tft_dc), .tft_rst_n(tft_rst_n)
    );
`endif

    flash_player player (
        .clk(clk80), .rst_n(rst_n), .ce(ce),
        .start(start), .song(song), .double_speed(double_speed),
        .miso(miso_sync), .mosi(mosi), .sclk(sclk), .cs_n(cs_n),
        .audio(ja7_audio), .segments(segments)
    );
endmodule
`default_nettype wire
