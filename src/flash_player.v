// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// Each ce is one microsecond. The flash uses mode 0 with a 500 kHz serial
// clock. Its continuous 03h read may pause with SCLK low between records.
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
    reg sampled_miso;
    reg [5:0] steve_index;
    wire [31:0] steve_record;
    steve_rom steve (.index(steve_index), .record(steve_record));

    // Both sources use the same note format. During playback, select_n stays
    // high for the built-in score and low for the entire flash transaction.
    wire [31:0] record = select_n ? steve_record : shift;
    wire [2:0] next_letter = record[31:29];
    wire [12:0] next_period = record[28:16];
    wire [15:0] next_ms = record[15:0];
    wire stop_record = (next_ms == 16'd0) || (next_ms == 16'hffff) ||
                       ((next_letter != 0) && (next_period == 0));
    reg active_event;
    reg [15:0] ms_left;
    reg [9:0] us_left;
    reg [12:0] half_period, half_left;
    reg [2:0] letter;

    // A descending ramp gives pulse density ramp / half_period. Accumulate
    // the remainder so fractional pulses carry into the next sample. The sum
    // is below twice the period, so one subtraction suffices for every pitch.
    reg rising;
    reg [12:0] residue;
    wire [12:0] ramp = half_left - 13'd1;
    wire [13:0] sum = {1'b0, residue} + {1'b0, ramp};
    wire [14:0] difference = {1'b0, sum} - {2'b0, half_period};
    wire pulse = !difference[14];
    wire event_ends = (us_left == 0) && (ms_left == 16'd1);
    wire take_record = (state == READY) && (!active_event || event_ends);
    wire cue = (state == IDLE) && start && !previous_start;
    wire shifting = (state == COMMAND) || (state == RECEIVE);
    wire [9:0] ms_reload = fast ? 10'd499 : 10'd999;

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
            sampled_miso <= 1'b0;
            fast <= 1'b0;
            steve_index <= 6'd0;
        end else if (ce) begin
            previous_start <= start;
            if (cue) begin
                state <= (song == 0) ? READY : COMMAND;
                select_n <= (song == 0);
                steve_index <= 6'd0;
                shift <= {8'h03, song, 18'b0};
                fast <= double_speed;
            end else if (shifting) begin
                sclk <= !sclk;
                if (!sclk) begin
                    sampled_miso <= miso; // Rising edge.
                end else begin
                    shift <= {shift[30:0], sampled_miso}; // Change MOSI on falling edge.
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

    // Prefetch takes 64 us; the shortest allowed event is 500 us. Installing
    // the next record on the final tick keeps SPI timing out of musical time.
    always @(posedge clk) begin
        if (!rst_n) begin
            active_event <= 1'b0;
            letter <= 0;
            audio <= 1'b0;
            rising <= 1'b0;
            residue <= 13'd0;
            ms_left <= 16'd0;
            us_left <= 10'd0;
            half_period <= 13'd0;
            half_left <= 13'd0;
        end else if (ce) begin
            if (take_record) begin
                active_event <= !stop_record;
                letter <= stop_record ? 3'd0 : next_letter;
                // Begin at the peak. Tied notes are a single record.
                rising <= 1'b0;
                residue <= 13'd0;
                audio <= !stop_record && (next_letter != 0);
                half_period <= next_period;
                half_left <= next_period;
                ms_left <= next_ms;
                us_left <= ms_reload;
            end else if (active_event) begin
                if (us_left == 0) begin
                    us_left <= ms_reload;
                    ms_left <= ms_left - 1'b1;
                end else begin
                    us_left <= us_left - 1'b1;
                end
                if (letter != 0) begin
                    // Complement alternate half-cycles to climb back up.
                    audio <= pulse ^ rising;
                    residue <= pulse ? difference[12:0] : sum[12:0];
                    if (half_left == 13'd1) begin
                        half_left <= half_period;
                        rising <= !rising;
                    end else begin
                        half_left <= ramp;
                    end
                end
            end
        end
    end

    always @* begin
        case (letter)
            3'd1: segments = 7'h77; // A
            3'd2: segments = 7'h7c; // b
            3'd3: segments = 7'h39; // C
            3'd4: segments = 7'h5e; // d
            3'd5: segments = 7'h79; // E
            3'd6: segments = 7'h71; // F
            3'd7: segments = 7'h3d; // G
            default: segments = 7'h00; // Rest or idle.
        endcase
    end
endmodule
`default_nettype wire
