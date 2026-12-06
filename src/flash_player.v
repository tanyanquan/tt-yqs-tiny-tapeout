// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// The mode 0 flash uses a serial clock at half the player enable rate.
// Its continuous 03h read may pause with SCLK low between records.
module flash_player (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       ce,
    input  wire       start,
    input  wire [5:0] song,
    input  wire       double_speed,
    input  wire       miso,
    output wire       cs_n,
    output reg        sclk,
    output wire       mosi,
    output reg        audio,
    output reg  [6:0] segments
);
    localparam IDLE = 2'd0, COMMAND = 2'd1, RECEIVE = 2'd2, READY = 2'd3;
    reg [1:0] state;
    reg select_n;
    reg previous_start, fast;
    reg [4:0] bit_index;
    reg [31:0] shift;
    reg [5:0] steve_index;
    wire [31:0] steve_record;
    steve_rom steve (.index(steve_index), .record(steve_record));

    // Both sources use the same note format. During playback, select_n stays
    // high for the built-in score and low for the entire flash transaction.
    wire [31:0] record = select_n ? steve_record : shift;
    wire [2:0] next_letter = record[31:29];
    // Duration 1 is reserved for external PWM. All frames carry a segment
    // mask and an eight-bit width. Bit 24 belongs only to score pitches.
    wire next_pwm = !select_n && (shift[15:0] == 16'd1);
    wire [12:0] next_period = next_pwm ? {5'b0, shift[23:16]} : record[28:16];
    wire [15:0] next_units = record[15:0];
    reg active_event;
    reg [15:0] units_left;
    reg [7:0] ticks_left;
    reg [12:0] half_period, half_left;
    reg sounding;
    reg [6:0] note_segments;
    wire next_sound = next_pwm || (next_letter != 0);
    wire stop_record = (next_units == 16'd0) || (next_units == 16'hffff) ||
                       (!next_pwm && (next_letter != 0) && (next_period == 0));
    reg pwm;
    reg [3:0] phase;
    // Clock enables only. SPI runs at the full player rate in both modes.
    // A melody advances on every 16th enable, including the last tick.
    wire step = pwm || (&phase);
    // Reuse the closing rest's timer to qualify release. After the first
    // low, each bounce high reloads 10.24 ms, even on the last timer tick.
    reg settling;
    wire closing_rest = select_n && (next_units == 0);
    wire [15:0] guard_units = fast ? 16'd128 : 16'd64;
    wire restart_guard = active_event && closing_rest &&
                         ((!start && !settling) || (start && settling));
    wire event_ends = !restart_guard && step && (ticks_left == 0) && (units_left == 16'd1);
    wire take_record = (state == READY) && (!active_event || event_ends);
    wire cue = (state == IDLE) && start && !previous_start;
    wire shifting = (state == COMMAND) || (state == RECEIVE);
    wire [7:0] tick_reload = fast ? 8'd79 : 8'd159;

    // The NOR ends a read on any CS rising edge. A dedicated flop avoids
    // combinational pulses as the controller changes between transfer states.
    assign cs_n = !rst_n || select_n;
    assign mosi = (state == COMMAND) && shift[31];

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= IDLE;
            select_n <= 1'b1;
            sclk <= 1'b0;
            previous_start <= 1'b1; // A cue held through reset must be released.
            bit_index <= 5'd31;
            shift <= 32'd0;
            fast <= 1'b0;
            steve_index <= 6'd0;
        end else if (ce) begin
            // Re-arm only after a played sequence reaches its end marker.
            // The next idle enable samples S1 and the selectors again.
            // Empty, erased and invalid streams must not keep retrying.
            previous_start <= start && !(take_record && active_event && next_units == 0);
            if (cue) begin
                state <= (song == 0) ? READY : COMMAND;
                select_n <= (song == 0);
                steve_index <= 6'd0;
                shift <= {8'h03, song, 18'b0};
                fast <= double_speed;
            end else if (shifting) begin
                sclk <= !sclk;
                // Capture the bit launched by the previous SCK fall.
                if (sclk) begin
                    shift <= {shift[30:0], miso}; // Change MOSI on falling edge.
                    bit_index <= bit_index - 1'b1; // Wrap to 31 for the next word.
                    if (bit_index == 0)
                        state <= (state == COMMAND) ? RECEIVE : READY;
                end
            end else if (take_record) begin
                if (stop_record) begin
                    state <= IDLE;
                    select_n <= 1'b1;
                end else if (select_n) begin
                    // The ROM presents the next note throughout this event.
                    steve_index <= steve_index + 1'b1;
                end else begin
                    state <= RECEIVE;
                end
            end
        end
    end

    // Prefetch takes 64 clocks. The shortest event lasts 80 clocks. Installing
    // the next record on the final tick keeps SPI timing out of musical time.
    always @(posedge clk) begin
        if (!rst_n) begin
            settling <= 1'b0;
            phase <= 4'd0;
            pwm <= 1'b0;
            active_event <= 1'b0;
            sounding <= 0;
            segments <= 0;
            audio <= 1'b0;
            units_left <= 16'd0;
            ticks_left <= 8'd0;
            half_period <= 13'd0;
            half_left <= 13'd0;
        end else if (ce) begin
            if (restart_guard) begin
                settling <= 1'b1;
                phase <= 4'd0;
                ticks_left <= tick_reload;
                units_left <= guard_units;
            end else if (take_record) begin
                settling <= 1'b0;
                phase <= 4'd0;
                pwm <= next_pwm;
                active_event <= !stop_record;
                // Capture before the SPI shift register starts the next word.
                segments <= stop_record ? 7'd0 : (next_pwm ? shift[31:25] : note_segments);
                sounding <= next_sound;
                audio <= !stop_record && next_sound && (next_period != 0);
                half_period <= next_period;
                half_left <= next_period;
                units_left <= next_units;
                ticks_left <= tick_reload;
            end else if (active_event && !step) begin
                phase <= phase + 1'b1;
            end else if (active_event) begin
                phase <= 4'd0;
                if (ticks_left == 0) begin
                    ticks_left <= tick_reload;
                    units_left <= units_left - 1'b1;
                end else begin
                    ticks_left <= ticks_left - 1'b1;
                end
                // PWM stays low after the first falling edge, even at width zero.
                if (sounding && (!pwm || audio)) begin
                    if (half_left == 13'd1) begin
                        half_left <= half_period;
                        audio <= !audio;
                    end else begin
                        half_left <= half_left - 1'b1;
                    end
                end
            end
        end
    end

    always @* begin
        case (next_letter)
            3'd1: note_segments = 7'h77; // A
            3'd2: note_segments = 7'h7c; // b
            3'd3: note_segments = 7'h39; // C
            3'd4: note_segments = 7'h5e; // d
            3'd5: note_segments = 7'h79; // E
            3'd6: note_segments = 7'h71; // F
            3'd7: note_segments = 7'h3d; // G
            default: note_segments = 7'h00; // Rest or idle.
        endcase
    end
endmodule
`default_nettype wire
