// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// Edit score/lead.txt and run python score/generate.py to refresh the table.
// The event table selects a written pitch and a duration in sixteenths.
// The tone table holds one precomputed divider and display glyph per reachable pitch.
module melody_score (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        ce,
    input  wire        load_event,
    input  wire [3:0]  transpose_magnitude,
    input  wire        transpose_down,
    output wire        last_event,
    output wire        next_sounding,
    output wire [3:0]  duration_ticks,
    output wire [12:0] half_reload,
    output wire [6:0]  note_segments
);
    // BEGIN generated score
    localparam EVENT_COUNT = 38;
    localparam INDEX_WIDTH = EVENT_COUNT > 1 ? $clog2(EVENT_COUNT) : 1;
    localparam PITCH_BITS = 6;
    function [PITCH_BITS+3:0] event_data;
        input [INDEX_WIDTH-1:0] address;
        case (address)
            // Bar 1
             0: event_data = {6'd21, 4'd4};  // E4
             1: event_data = {6'd12, 4'd4};  // G3
             2: event_data = {6'd0, 4'd2};  // R
             3: event_data = {6'd24, 4'd2};  // G4
             4: event_data = {6'd21, 4'd3};  // E4
             5: event_data = {6'd28, 4'd1};  // B4
            // Bar 2
             6: event_data = {6'd26, 4'd3};  // A4
             7: event_data = {6'd24, 4'd1};  // G4
             8: event_data = {6'd21, 4'd4};  // E4
             9: event_data = {6'd12, 4'd2};  // G3
            10: event_data = {6'd14, 4'd2};  // A3
            11: event_data = {6'd17, 4'd2};  // C4
            12: event_data = {6'd21, 4'd2};  // E4
            // Bar 3
            13: event_data = {6'd0, 4'd10};  // R
            14: event_data = {6'd36, 4'd2};  // G5
            15: event_data = {6'd33, 4'd2};  // E5
            16: event_data = {6'd34, 4'd2};  // F5
            // Bar 4
            17: event_data = {6'd0, 4'd8};  // R
            18: event_data = {6'd12, 4'd2};  // G3
            19: event_data = {6'd14, 4'd2};  // A3
            20: event_data = {6'd21, 4'd2};  // E4
            21: event_data = {6'd19, 4'd2};  // D4
            // Bar 5
            22: event_data = {6'd19, 4'd14};  // D4
            23: event_data = {6'd17, 4'd2};  // C4
            // Bar 6
            24: event_data = {6'd0, 4'd8};  // R
            25: event_data = {6'd12, 4'd2};  // G3
            26: event_data = {6'd14, 4'd2};  // A3
            27: event_data = {6'd17, 4'd2};  // C4
            28: event_data = {6'd21, 4'd2};  // E4
            // Bar 7
            29: event_data = {6'd0, 4'd10};  // R
            30: event_data = {6'd24, 4'd2};  // G4
            31: event_data = {6'd21, 4'd2};  // E4
            32: event_data = {6'd19, 4'd2};  // D4
            // Bar 8
            33: event_data = {6'd0, 4'd8};  // R
            34: event_data = {6'd12, 4'd2};  // G3
            35: event_data = {6'd14, 4'd2};  // A3
            36: event_data = {6'd17, 4'd2};  // C4
            37: event_data = {6'd21, 4'd2};  // E4
            default: event_data = 1;  // one-tick rest
        endcase
    endfunction

    function [19:0] tone_data;
        input [PITCH_BITS-1:0] pitch;
        case (pitch)
             0: tone_data = {13'd5101, 7'h3d};  // G2
             1: tone_data = {13'd4815, 7'h3d};  // G#2
             2: tone_data = {13'd4544, 7'h77};  // A2
             3: tone_data = {13'd4289, 7'h77};  // A#2
             4: tone_data = {13'd4049, 7'h7c};  // B2
             5: tone_data = {13'd3821, 7'h39};  // C3
             6: tone_data = {13'd3607, 7'h39};  // C#3
             7: tone_data = {13'd3404, 7'h5e};  // D3
             8: tone_data = {13'd3213, 7'h5e};  // D#3
             9: tone_data = {13'd3033, 7'h79};  // E3
            10: tone_data = {13'd2862, 7'h71};  // F3
            11: tone_data = {13'd2702, 7'h71};  // F#3
            12: tone_data = {13'd2550, 7'h3d};  // G3
            13: tone_data = {13'd2407, 7'h3d};  // G#3
            14: tone_data = {13'd2272, 7'h77};  // A3
            15: tone_data = {13'd2144, 7'h77};  // A#3
            16: tone_data = {13'd2024, 7'h7c};  // B3
            17: tone_data = {13'd1910, 7'h39};  // C4
            18: tone_data = {13'd1803, 7'h39};  // C#4
            19: tone_data = {13'd1702, 7'h5e};  // D4
            20: tone_data = {13'd1606, 7'h5e};  // D#4
            21: tone_data = {13'd1516, 7'h79};  // E4
            22: tone_data = {13'd1431, 7'h71};  // F4
            23: tone_data = {13'd1350, 7'h71};  // F#4
            24: tone_data = {13'd1275, 7'h3d};  // G4
            25: tone_data = {13'd1203, 7'h3d};  // G#4
            26: tone_data = {13'd1135, 7'h77};  // A4
            27: tone_data = {13'd1072, 7'h77};  // A#4
            28: tone_data = {13'd1011, 7'h7c};  // B4
            29: tone_data = {13'd955, 7'h39};  // C5
            30: tone_data = {13'd901, 7'h39};  // C#5
            31: tone_data = {13'd850, 7'h5e};  // D5
            32: tone_data = {13'd803, 7'h5e};  // D#5
            33: tone_data = {13'd757, 7'h79};  // E5
            34: tone_data = {13'd715, 7'h71};  // F5
            35: tone_data = {13'd675, 7'h71};  // F#5
            36: tone_data = {13'd637, 7'h3d};  // G5
            37: tone_data = {13'd601, 7'h3d};  // G#5
            38: tone_data = {13'd567, 7'h77};  // A5
            39: tone_data = {13'd535, 7'h77};  // A#5
            40: tone_data = {13'd505, 7'h7c};  // B5
            41: tone_data = {13'd477, 7'h39};  // C6
            42: tone_data = {13'd450, 7'h39};  // C#6
            43: tone_data = {13'd425, 7'h5e};  // D6
            44: tone_data = {13'd401, 7'h5e};  // D#6
            45: tone_data = {13'd378, 7'h79};  // E6
            46: tone_data = {13'd357, 7'h71};  // F6
            47: tone_data = {13'd337, 7'h71};  // F#6
            48: tone_data = {13'd318, 7'h3d};  // G6
            default: tone_data = 0;
        endcase
    endfunction
    // END generated score
    localparam integer LAST_INDEX = EVENT_COUNT - 1;
    // While a note sounds, index already points to the next event. Wrapping
    // to zero means the currently sounding event is the last one in the score.
    reg [INDEX_WIDTH-1:0] index;
    assign last_event = index == 0;
    wire [PITCH_BITS-1:0] base_pitch;
    assign {base_pitch, duration_ticks} = event_data(index);
    assign next_sounding = base_pitch != 0;

    reg [PITCH_BITS-1:0] pitch;
    wire [3:0] magnitude = transpose_magnitude > 4'd12 ? 4'd12 : transpose_magnitude;
    wire [PITCH_BITS-1:0] semitones = {{(PITCH_BITS-4){1'b0}}, magnitude};
    assign {half_reload, note_segments} = tone_data(pitch);

    always @(posedge clk) begin
        if (!rst_n) begin
            index <= 0;
            pitch <= 0;
        end else if (ce && load_event) begin
            index <= index == LAST_INDEX[INDEX_WIDTH-1:0] ? 0 : index + 1'b1;
            pitch <= transpose_down ? base_pitch - semitones : base_pitch + semitones;
        end
    end
endmodule
