// SPDX-License-Identifier: Apache-2.0
// Generated from score/lead.txt by score/generate_steve_rom.py.
`default_nettype none
module steve_rom (
    input wire [5:0] index,
    output reg [31:0] record
);
    always @* begin
        case (index)
            6'd0: record = 32'ha5ed01f4;  // Bar 1: E4, 500 ms
            6'd1: record = 32'he9f701f4;  // Bar 1: G3, 500 ms
            6'd2: record = 32'h000000fa;  // Bar 1: R, 250 ms
            6'd3: record = 32'he4fc00fa;  // Bar 1: G4, 250 ms
            6'd4: record = 32'ha5ed0177;  // Bar 1: E4, 375 ms
            6'd5: record = 32'h43f4007d;  // Bar 1: B4, 125 ms
            6'd6: record = 32'h24700177;  // Bar 2: A4, 375 ms
            6'd7: record = 32'he4fc007d;  // Bar 2: G4, 125 ms
            6'd8: record = 32'ha5ed01f4;  // Bar 2: E4, 500 ms
            6'd9: record = 32'he9f700fa;  // Bar 2: G3, 250 ms
            6'd10: record = 32'h28e100fa;  // Bar 2: A3, 250 ms
            6'd11: record = 32'h677700fa;  // Bar 2: C4, 250 ms
            6'd12: record = 32'ha5ed00fa;  // Bar 2: E4, 250 ms
            6'd13: record = 32'h000004e2;  // Bar 3: R, 1250 ms
            6'd14: record = 32'he27e00fa;  // Bar 3: G5, 250 ms
            6'd15: record = 32'ha2f600fa;  // Bar 3: E5, 250 ms
            6'd16: record = 32'hc2cc00fa;  // Bar 3: F5, 250 ms
            6'd17: record = 32'h000003e8;  // Bar 4: R, 1000 ms
            6'd18: record = 32'he9f700fa;  // Bar 4: G3, 250 ms
            6'd19: record = 32'h28e100fa;  // Bar 4: A3, 250 ms
            6'd20: record = 32'ha5ed00fa;  // Bar 4: E4, 250 ms
            6'd21: record = 32'h86a707d0;  // Bar 4: D4, 2000 ms
            6'd22: record = 32'h677700fa;  // Bar 5: C4, 250 ms
            6'd23: record = 32'h000003e8;  // Bar 6: R, 1000 ms
            6'd24: record = 32'he9f700fa;  // Bar 6: G3, 250 ms
            6'd25: record = 32'h28e100fa;  // Bar 6: A3, 250 ms
            6'd26: record = 32'h677700fa;  // Bar 6: C4, 250 ms
            6'd27: record = 32'ha5ed00fa;  // Bar 6: E4, 250 ms
            6'd28: record = 32'h000004e2;  // Bar 7: R, 1250 ms
            6'd29: record = 32'he4fc00fa;  // Bar 7: G4, 250 ms
            6'd30: record = 32'ha5ed00fa;  // Bar 7: E4, 250 ms
            6'd31: record = 32'h86a700fa;  // Bar 7: D4, 250 ms
            6'd32: record = 32'h000003e8;  // Bar 8: R, 1000 ms
            6'd33: record = 32'he9f700fa;  // Bar 8: G3, 250 ms
            6'd34: record = 32'h28e100fa;  // Bar 8: A3, 250 ms
            6'd35: record = 32'h677700fa;  // Bar 8: C4, 250 ms
            6'd36: record = 32'ha5ed00fa;  // Bar 8: E4, 250 ms
            default: record = 32'd0;  // End of song
        endcase
    end
endmodule
`default_nettype wire
