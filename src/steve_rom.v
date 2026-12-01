// SPDX-License-Identifier: Apache-2.0
// Generated from score/lead.txt by score/generate_steve_rom.py.
`default_nettype none
module steve_rom (
    input wire [5:0] index,
    output reg [31:0] record
);
    // Repeated tones and durations share entries in two small tables.
    reg [3:0] tone_id;
    reg [2:0] duration_id;
    always @* begin
        case (index)
            6'd0: {tone_id, duration_id} = {4'd7, 3'd4};  // Bar 1: E4, 500 ms
            6'd1: {tone_id, duration_id} = {4'd11, 3'd4};  // Bar 1: G3, 500 ms
            6'd2: {tone_id, duration_id} = {4'd0, 3'd2};  // Bar 1: R, 250 ms
            6'd3: {tone_id, duration_id} = {4'd10, 3'd2};  // Bar 1: G4, 250 ms
            6'd4: {tone_id, duration_id} = {4'd7, 3'd3};  // Bar 1: E4, 375 ms
            6'd5: {tone_id, duration_id} = {4'd3, 3'd1};  // Bar 1: B4, 125 ms
            6'd6: {tone_id, duration_id} = {4'd1, 3'd3};  // Bar 2: A4, 375 ms
            6'd7: {tone_id, duration_id} = {4'd10, 3'd1};  // Bar 2: G4, 125 ms
            6'd8: {tone_id, duration_id} = {4'd7, 3'd4};  // Bar 2: E4, 500 ms
            6'd9: {tone_id, duration_id} = {4'd11, 3'd2};  // Bar 2: G3, 250 ms
            6'd10: {tone_id, duration_id} = {4'd2, 3'd2};  // Bar 2: A3, 250 ms
            6'd11: {tone_id, duration_id} = {4'd4, 3'd2};  // Bar 2: C4, 250 ms
            6'd12: {tone_id, duration_id} = {4'd7, 3'd2};  // Bar 2: E4, 250 ms
            6'd13: {tone_id, duration_id} = {4'd0, 3'd6};  // Bar 3: R, 1250 ms
            6'd14: {tone_id, duration_id} = {4'd9, 3'd2};  // Bar 3: G5, 250 ms
            6'd15: {tone_id, duration_id} = {4'd6, 3'd2};  // Bar 3: E5, 250 ms
            6'd16: {tone_id, duration_id} = {4'd8, 3'd2};  // Bar 3: F5, 250 ms
            6'd17: {tone_id, duration_id} = {4'd0, 3'd5};  // Bar 4: R, 1000 ms
            6'd18: {tone_id, duration_id} = {4'd11, 3'd2};  // Bar 4: G3, 250 ms
            6'd19: {tone_id, duration_id} = {4'd2, 3'd2};  // Bar 4: A3, 250 ms
            6'd20: {tone_id, duration_id} = {4'd7, 3'd2};  // Bar 4: E4, 250 ms
            6'd21: {tone_id, duration_id} = {4'd5, 3'd7};  // Bar 4: D4, 2000 ms
            6'd22: {tone_id, duration_id} = {4'd4, 3'd2};  // Bar 5: C4, 250 ms
            6'd23: {tone_id, duration_id} = {4'd0, 3'd5};  // Bar 6: R, 1000 ms
            6'd24: {tone_id, duration_id} = {4'd11, 3'd2};  // Bar 6: G3, 250 ms
            6'd25: {tone_id, duration_id} = {4'd2, 3'd2};  // Bar 6: A3, 250 ms
            6'd26: {tone_id, duration_id} = {4'd4, 3'd2};  // Bar 6: C4, 250 ms
            6'd27: {tone_id, duration_id} = {4'd7, 3'd2};  // Bar 6: E4, 250 ms
            6'd28: {tone_id, duration_id} = {4'd0, 3'd6};  // Bar 7: R, 1250 ms
            6'd29: {tone_id, duration_id} = {4'd10, 3'd2};  // Bar 7: G4, 250 ms
            6'd30: {tone_id, duration_id} = {4'd7, 3'd2};  // Bar 7: E4, 250 ms
            6'd31: {tone_id, duration_id} = {4'd5, 3'd2};  // Bar 7: D4, 250 ms
            6'd32: {tone_id, duration_id} = {4'd0, 3'd5};  // Bar 8: R, 1000 ms
            6'd33: {tone_id, duration_id} = {4'd11, 3'd2};  // Bar 8: G3, 250 ms
            6'd34: {tone_id, duration_id} = {4'd2, 3'd2};  // Bar 8: A3, 250 ms
            6'd35: {tone_id, duration_id} = {4'd4, 3'd2};  // Bar 8: C4, 250 ms
            6'd36: {tone_id, duration_id} = {4'd7, 3'd2};  // Bar 8: E4, 250 ms
            default: {tone_id, duration_id} = 0;  // End of song
        endcase
    end

    always @* begin
        // Each tone specifies a display letter and a half-period in microseconds.
        case (tone_id)
            4'd1: record[31:16] = {3'd1, 13'd1136};
            4'd2: record[31:16] = {3'd1, 13'd2273};
            4'd3: record[31:16] = {3'd2, 13'd1012};
            4'd4: record[31:16] = {3'd3, 13'd1911};
            4'd5: record[31:16] = {3'd4, 13'd1703};
            4'd6: record[31:16] = {3'd5, 13'd758};
            4'd7: record[31:16] = {3'd5, 13'd1517};
            4'd8: record[31:16] = {3'd6, 13'd716};
            4'd9: record[31:16] = {3'd7, 13'd638};
            4'd10: record[31:16] = {3'd7, 13'd1276};
            4'd11: record[31:16] = {3'd7, 13'd2551};
            default: record[31:16] = 16'd0;
        endcase
        case (duration_id)
            3'd1: record[15:0] = 16'd125;
            3'd2: record[15:0] = 16'd250;
            3'd3: record[15:0] = 16'd375;
            3'd4: record[15:0] = 16'd500;
            3'd5: record[15:0] = 16'd1000;
            3'd6: record[15:0] = 16'd1250;
            3'd7: record[15:0] = 16'd2000;
            default: record[15:0] = 16'd0;
        endcase
    end
endmodule
`default_nettype wire
