`default_nettype none
module arty_top (
    input  wire       clk100,
    input  wire [1:0] btn,
    input  wire       sw0,
    output wire [0:0] ja
);
    // FPGA configuration initializes reset high until two oscillator edges pass.
    (* ASYNC_REG = "TRUE" *) reg [1:0] reset_sync = 2'b11;
    (* ASYNC_REG = "TRUE" *) reg [1:0] button_sync = 2'b00;
    (* ASYNC_REG = "TRUE" *) reg [1:0] speed_sync = 2'b00;
    always @(posedge clk100) begin
        reset_sync  <= {reset_sync[0], btn[1]};
        button_sync <= {button_sync[0], btn[0]};
        speed_sync  <= {speed_sync[0], sw0};
    end

    wire rst_n = ~reset_sync[1];
    reg [6:0] clock_count;
    wire ce = (clock_count == 7'd99);
    always @(posedge clk100) begin
        if (!rst_n || ce)
            clock_count <= 7'd0;
        else
            clock_count <= clock_count + 1'b1;
    end

    // Accept either button transition after 10,000 consecutive 1 us samples.
    // Power-up/reset requires a stable release before the first press.
    reg [13:0] debounce_count;
    reg stable_button;
    reg start_pulse;
    always @(posedge clk100) begin
        if (!rst_n) begin
            debounce_count <= 14'd0;
            stable_button  <= 1'b1;
            start_pulse    <= 1'b0;
        end else if (ce) begin
            start_pulse <= 1'b0;
            if (button_sync[1] == stable_button) begin
                debounce_count <= 14'd0;
            end else if (debounce_count == 14'd9999) begin
                stable_button  <= button_sync[1];
                start_pulse    <= button_sync[1];
                debounce_count <= 14'd0;
            end else begin
                debounce_count <= debounce_count + 1'b1;
            end
        end
    end

    melody_core player (
        .clk(clk100),
        .rst_n(rst_n),
        .ce(ce),
        .start(start_pulse),
        .double_speed(speed_sync[1]),
        .audio(ja[0])
    );
endmodule
`default_nettype wire
