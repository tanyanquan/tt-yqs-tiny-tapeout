`default_nettype none
module arty_top (
    input  wire       clk100,
    input  wire [3:0] btn,
    input  wire [3:0] sw,
    output wire [7:0] ja
);
    // BTN1 starts asserted at configuration until two oscillator edges pass.
    (* ASYNC_REG = "TRUE" *) reg [3:0] btn_meta = 4'b0010, btn_sync = 4'b0010;
    (* ASYNC_REG = "TRUE" *) reg [3:0] sw_meta = 4'b0000, sw_sync = 4'b0000;
    always @(posedge clk100) begin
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

    wire [2:0] controls = {btn_sync[3], btn_sync[2], btn_sync[0]};
    wire [2:0] pressed;
    genvar i;
    generate for (i = 0; i < 3; i = i + 1) begin : debounce
        // Qualify each press and release independently over 10,000 1 us samples.
        reg [13:0] count;
        reg stable, pulse;
        always @(posedge clk100) begin
            if (!rst_n) begin
                count  <= 0;
                stable <= 1'b1; // Require release before the first press.
                pulse  <= 1'b0;
            end else if (ce) begin
                pulse <= 1'b0;
                if (controls[i] == stable)
                    count <= 0;
                else if (count == 14'd9999) begin
                    count  <= 0;
                    stable <= controls[i];
                    pulse  <= controls[i];
                end else
                    count <= count + 1'b1;
            end
        end
        assign pressed[i] = pulse;
    end endgenerate

    // A pitch button stores all four switch bits. SW0 is then free for tempo.
    reg [3:0] magnitude;
    reg down;
    always @(posedge clk100) begin
        if (!rst_n) begin
            magnitude <= 0;
            down <= 1'b0;
        end else if (ce && (pressed[1] ^ pressed[2])) begin
            magnitude <= sw_sync;
            down <= pressed[2];
        end
    end

    melody_core player (
        .clk(clk100), .rst_n(rst_n), .ce(ce),
        .start(pressed[0]), .double_speed(sw_sync[0]),
        .transpose_magnitude(magnitude), .transpose_down(down),
        .show_transpose(sw_sync[1]),
        .audio(ja[0]), .segments(ja[7:1])
    );
endmodule
`default_nettype wire
