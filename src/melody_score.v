// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// Edit score/lead.txt and run python score/generate.py to refresh the table.
// Each row holds the 1 MHz half-period reload and a duration in sixteenths.
module melody_score (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        ce,
    input  wire        advance,
    output wire        last_event,
    output reg  [11:0] half_reload,
    output reg  [3:0]  duration_ticks
);
    // BEGIN generated score
    localparam EVENT_COUNT = 38;
    localparam INDEX_WIDTH = EVENT_COUNT > 1 ? $clog2(EVENT_COUNT) : 1;
    function [15:0] lookup;
        input [INDEX_WIDTH-1:0] address;
        case (address)
            // Bar 1
             0: lookup = {12'd1516, 4'd4};  // E4
             1: lookup = {12'd2550, 4'd4};  // G3
             2: lookup = {12'd0, 4'd2};  // R
             3: lookup = {12'd1275, 4'd2};  // G4
             4: lookup = {12'd1516, 4'd3};  // E4
             5: lookup = {12'd1011, 4'd1};  // B4
            // Bar 2
             6: lookup = {12'd1135, 4'd3};  // A4
             7: lookup = {12'd1275, 4'd1};  // G4
             8: lookup = {12'd1516, 4'd4};  // E4
             9: lookup = {12'd2550, 4'd2};  // G3
            10: lookup = {12'd2272, 4'd2};  // A3
            11: lookup = {12'd1910, 4'd2};  // C4
            12: lookup = {12'd1516, 4'd2};  // E4
            // Bar 3
            13: lookup = {12'd0, 4'd10};  // R
            14: lookup = {12'd637, 4'd2};  // G5
            15: lookup = {12'd757, 4'd2};  // E5
            16: lookup = {12'd715, 4'd2};  // F5
            // Bar 4
            17: lookup = {12'd0, 4'd8};  // R
            18: lookup = {12'd2550, 4'd2};  // G3
            19: lookup = {12'd2272, 4'd2};  // A3
            20: lookup = {12'd1516, 4'd2};  // E4
            21: lookup = {12'd1702, 4'd2};  // D4
            // Bar 5
            22: lookup = {12'd1702, 4'd14};  // D4
            23: lookup = {12'd1910, 4'd2};  // C4
            // Bar 6
            24: lookup = {12'd0, 4'd8};  // R
            25: lookup = {12'd2550, 4'd2};  // G3
            26: lookup = {12'd2272, 4'd2};  // A3
            27: lookup = {12'd1910, 4'd2};  // C4
            28: lookup = {12'd1516, 4'd2};  // E4
            // Bar 7
            29: lookup = {12'd0, 4'd10};  // R
            30: lookup = {12'd1275, 4'd2};  // G4
            31: lookup = {12'd1516, 4'd2};  // E4
            32: lookup = {12'd1702, 4'd2};  // D4
            // Bar 8
            33: lookup = {12'd0, 4'd8};  // R
            34: lookup = {12'd2550, 4'd2};  // G3
            35: lookup = {12'd2272, 4'd2};  // A3
            36: lookup = {12'd1910, 4'd2};  // C4
            37: lookup = {12'd1516, 4'd2};  // E4
            default: lookup = {12'd0, 4'd1};
        endcase
    endfunction
    // END generated score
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

    always @* {half_reload, duration_ticks} = lookup(address);
endmodule
