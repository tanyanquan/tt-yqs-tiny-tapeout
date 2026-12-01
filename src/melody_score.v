// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// Bring-up score: A4, rest, A4, E5. One tick is a sixteenth note.
// Edit the event count and this table together when replacing the phrase.
module melody_score (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        ce,
    input  wire        advance,
    output wire        last_event,
    output reg  [11:0] half_reload,
    output reg  [3:0]  duration_ticks
);
    localparam EVENT_COUNT = 4;
    localparam INDEX_WIDTH = EVENT_COUNT > 1 ? $clog2(EVENT_COUNT) : 1;
    localparam integer LAST_INDEX = EVENT_COUNT - 1;
    reg  [INDEX_WIDTH-1:0] index;
    wire [INDEX_WIDTH-1:0] next_index = last_event ? {INDEX_WIDTH{1'b0}} : index + 1'b1;
    // Present the next row before the event boundary so the pin can change on it.
    wire [INDEX_WIDTH-1:0] address = advance ? next_index : index;
    assign last_event = index == LAST_INDEX[INDEX_WIDTH-1:0];

    always @(posedge clk) begin
        if (!rst_n)
            index <= 0;
        else if (ce && advance)
            index <= next_index;
    end

    // Counter reload = round(1 MHz / (2 * pitch in Hz)) - 1.
    localparam [11:0] REST = 12'd0, A4 = 12'd1135, E5 = 12'd757;
    localparam [3:0] QUARTER = 4'd4;

    always @* begin
        case (address)
            0:       begin half_reload = A4;   duration_ticks = QUARTER; end
            1:       begin half_reload = REST; duration_ticks = QUARTER; end
            2:       begin half_reload = A4;   duration_ticks = QUARTER; end
            3:       begin half_reload = E5;   duration_ticks = QUARTER; end
            default: begin half_reload = REST; duration_ticks = 4'd1;    end
        endcase
    end
endmodule
