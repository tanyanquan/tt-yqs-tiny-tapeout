// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// Each ce advances musical time by one microsecond. All flops use clk.
module melody_core (
    input  wire clk,
    input  wire rst_n,
    input  wire ce,
    input  wire start,
    input  wire double_speed,
    input  wire [3:0] transpose_magnitude,
    input  wire transpose_down,
    input  wire show_transpose,
    output reg  audio,
    output wire [6:0] segments
);
    reg playing, sounding, previous_start, fast;
    reg [16:0] tick_counter;
    reg [3:0]  ticks_left;
    reg [12:0] half_counter;

    wire start_play = !playing && start && !previous_start;
    wire event_end = playing && tick_counter == 0 && ticks_left == 0;
    wire last_event;
    wire load_event = start_play || (event_end && !last_event);
    wire next_sounding;
    wire [12:0] half_reload;
    wire [3:0] ticks_minus_one;
    wire [6:0] note_segments;
    melody_score score (
        .clk(clk), .rst_n(rst_n), .ce(ce), .load_event(load_event),
        .transpose_magnitude(transpose_magnitude), .transpose_down(transpose_down),
        .last_event(last_event), .next_sounding(next_sounding), .ticks_minus_one(ticks_minus_one),
        .half_reload(half_reload), .note_segments(note_segments)
    );
    // The preview reads the live switches even during a rest or before the cue.
    // The single digit uses A, b and C for 10, 11 and 12 semitones.
    function [6:0] magnitude_segments;
        input [3:0] value;
        case (value)
            4'd0:  magnitude_segments = 7'h3f;
            4'd1:  magnitude_segments = 7'h06;
            4'd2:  magnitude_segments = 7'h5b;
            4'd3:  magnitude_segments = 7'h4f;
            4'd4:  magnitude_segments = 7'h66;
            4'd5:  magnitude_segments = 7'h6d;
            4'd6:  magnitude_segments = 7'h7d;
            4'd7:  magnitude_segments = 7'h07;
            4'd8:  magnitude_segments = 7'h7f;
            4'd9:  magnitude_segments = 7'h6f;
            4'd10: magnitude_segments = 7'h77;
            4'd11: magnitude_segments = 7'h7c;
            default: magnitude_segments = 7'h39;  // 12-15 clamp to one octave
        endcase
    endfunction
    assign segments = !rst_n ? 7'b0 : show_transpose ? magnitude_segments(transpose_magnitude) :
                      sounding ? note_segments : 7'b0;

    // Sixteenth note: 125,000 enables at 120 BPM, 62,500 at 240 BPM.
    wire tick_speed = start_play ? double_speed : fast;
    wire [16:0] tick_reload = tick_speed ? 17'd62499 : 17'd124999;

    always @(posedge clk) begin
        if (!rst_n) begin
            playing <= 1'b0;
            sounding <= 1'b0;
            previous_start <= 1'b1;  // Arm after observing a low synchronized cue.
            fast <= 1'b0;
            tick_counter <= 17'd0;
            ticks_left <= 4'd0;
            half_counter <= 13'd0;
            audio <= 1'b0;
        end else if (ce) begin
            previous_start <= start;
            if (start_play)
                fast <= double_speed;

            if (load_event) begin
                playing <= 1'b1;
                sounding <= next_sounding;
                tick_counter <= tick_reload;
                ticks_left <= ticks_minus_one;
                half_counter <= 0;
                audio <= next_sounding;
            end else if (event_end) begin
                playing <= 1'b0;
                sounding <= 1'b0;
                audio <= 1'b0;
            end else if (playing) begin
                if (tick_counter == 0) begin
                    tick_counter <= tick_reload;
                    ticks_left <= ticks_left - 1'b1;
                end else begin
                    tick_counter <= tick_counter - 1'b1;
                end

                if (sounding) begin
                    if (half_counter == half_reload) begin
                        half_counter <= 0;
                        audio <= !audio;
                    end else begin
                        half_counter <= half_counter + 1'b1;
                    end
                end
            end
        end
    end
endmodule
