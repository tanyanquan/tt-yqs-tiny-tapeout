// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// Each ce advances musical time by one microsecond. All flops use clk.
module melody_core (
    input  wire clk,
    input  wire rst_n,
    input  wire ce,
    input  wire start,
    input  wire double_speed,
    output reg  audio
);
    reg playing, previous_start, fast;
    reg [16:0] tick_counter;
    reg [3:0]  ticks_left;
    reg [11:0] half_counter;

    wire start_play = !playing && start && !previous_start;
    wire event_end = playing && tick_counter == 0 && ticks_left == 0;
    wire last_event;
    wire [11:0] half_reload;
    wire [3:0] duration_ticks;
    melody_score score (
        .clk(clk), .rst_n(rst_n), .ce(ce), .advance(event_end),
        .last_event(last_event), .half_reload(half_reload), .duration_ticks(duration_ticks)
    );

    // Sixteenth note: 125,000 enables at 120 BPM, 62,500 at 240 BPM.
    wire tick_speed = start_play ? double_speed : fast;
    wire [16:0] tick_reload = tick_speed ? 17'd62499 : 17'd124999;

    always @(posedge clk) begin
        if (!rst_n) begin
            playing <= 1'b0;
            previous_start <= start;
            fast <= 1'b0;
            tick_counter <= 17'd0;
            ticks_left <= 4'd0;
            half_counter <= 12'd0;
            audio <= 1'b0;
        end else if (ce) begin
            previous_start <= start;
            if (start_play)
                fast <= double_speed;

            if (start_play || (event_end && !last_event)) begin
                playing <= 1'b1;
                tick_counter <= tick_reload;
                ticks_left <= duration_ticks - 1'b1;
                half_counter <= half_reload;
                audio <= half_reload != 0;
            end else if (event_end) begin
                playing <= 1'b0;
                audio <= 1'b0;
            end else if (playing) begin
                if (tick_counter == 0) begin
                    tick_counter <= tick_reload;
                    ticks_left <= ticks_left - 1'b1;
                end else begin
                    tick_counter <= tick_counter - 1'b1;
                end

                if (half_counter == 0) begin
                    half_counter <= half_reload;
                    if (half_reload != 0)
                        audio <= !audio;
                end else begin
                    half_counter <= half_counter - 1'b1;
                end
            end
        end
    end
endmodule
