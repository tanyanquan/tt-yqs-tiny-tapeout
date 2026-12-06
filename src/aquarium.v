`default_nettype none
// Write-only ST7735S, SPI mode 0. One enable every 62.5 ns.
// The LCD keeps the picture. The only storage here is scan/animation state.
module aquarium (
    input wire clk, ce, rst_n, singing,
    output reg tft_cs_n, tft_sck, tft_mosi, tft_dc, tft_rst_n
);
    // A scan is 160 * 80 * 64 enables, or 51.2 ms. Use blank scans for
    // power-up and command delays instead of a second long counter.
    localparam RESET_LCD=4, WAKE=7, CONFIGURE=10, RESTART=13, DRAW=14;
    (* fsm_encoding = "none" *) reg [3:0] state;
    reg [5:0] phase; // four enables per bit at 4 MHz
    reg [7:0] x;
    reg [6:0] y;
    reg [6:0] frame;
    reg mouth;
    wire origin = (x == 0 && y == 0);
    wire [3:0] address = {x[2:0],phase[5]};
    reg [8:0] init_byte; // {data/command, byte}
    always @* begin
        // Minimal setup for the 160x80 glass. Landscape GRAM offsets +1,+26.
        case (address)
            0:  init_byte = 9'h03a; // COLMOD
            1:  init_byte = 9'h105; // RGB565
            2:  init_byte = 9'h036; // MADCTL
            3:  init_byte = 9'h178;
            4:  init_byte = 9'h021; // INVON
            5:  init_byte = 9'h029; // DISPON
            6:  init_byte = 9'h02a; // columns 1..160
            8:  init_byte = 9'h101;
            10: init_byte = 9'h1a0;
            11: init_byte = 9'h02b; // rows 26..105
            13: init_byte = 9'h11a;
            15: init_byte = 9'h169;
            default: init_byte = 9'h100;
        endcase
        case (state)
            RESET_LCD: init_byte = 9'h001;
            WAKE:      init_byte = 9'h011;
            RESTART:   init_byte = 9'h02c;
            default: ;
        endcase
    end

    // A 4x4 block is one pixel of the illustration. The fish has the
    // silhouette and little legs of the metal artwork in macros/draw_fish.py.
    wire [5:0] col = x[7:2];
    wire [4:0] row = y[6:2];
    // Slide by a single physical pixel per refresh, then quantize the
    // sprite to 4x4 blocks. A round trip is 128 refreshes (6.55 seconds).
    wire [5:0] swim_phase = frame[5:0] ^ {6{frame[6]}};
    wire [1:0] bob = frame[3:2] ^ {2{frame[4]}};
    wire [7:0] local_x = x - {2'b00, swim_phase};
    wire [6:0] local_y = y - {5'b0, bob};
    // The outstretched hands span columns 1..23. Reflect the sprite
    // about column 12 on the return leg, leaving the tank stationary.
    wire [5:0] sprite_col = local_x[7:2];
    wire [5:0] u = frame[6] ? 6'd24 - sprite_col : sprite_col;
    wire [4:0] v = local_y[6:2];
    // Select the transmitted bit of each constant before compositing.
    function automatic color(input [3:0] bit_index, input [15:0] rgb);
        color = rgb[bit_index];
    endfunction
    reg pixel_bit;
    always @* begin
        // Three water bands, a sunlit strip of sand and two kelp stalks.
        pixel_bit = row < 8 ? color(~phase[5:2], 16'h0557) :
                    row < 12 ? color(~phase[5:2], 16'h0434) : color(~phase[5:2], 16'h02f0);
        if (row >= 18)
            pixel_bit = row[0] ? color(~phase[5:2], 16'he50b) : color(~phase[5:2], 16'hfeaf);
        if (row >= 12 && row < 18 && (col == 1 || col == 38))
            pixel_bit = color(~phase[5:2], 16'h0590);
        if (row >= 12 && row < 18 && row[0] && (col == 2 || col == 37))
            pixel_bit = color(~phase[5:2], 16'h07b2);
        // Two rising bubbles, half a cycle apart.
        if ((col == 3 && row == {1'b0, ~frame[5:2]}) ||
            (col == 36 && row == {1'b0, frame[5], ~frame[4:2]}))
            pixel_bit = color(~phase[5:2], 16'hbfff);
        if (u >= 2 && u < 23) begin
            if ((v == 3 && u >= 12 && u <= 13) ||
                (v == 4 && u >= 11 && u <= 14)) pixel_bit = color(~phase[5:2], 16'heb23);
            if (u < 7 && (v == 9 || (u <= 4 && v >= 8 && v <= 10) ||
                (u == 2 && (v == 7 || v == 11) && frame[2]))) pixel_bit = color(~phase[5:2], 16'heb23);
            if ((v >= 5 && v <= 12 && u >= 9 && u <= 18) ||
                (v >= 6 && v <= 11 && u >= 8 && u <= 20) ||
                (v >= 7 && v <= 10 && u >= 7 && u <= 21) ||
                (v == 9 && u >= 5))
                pixel_bit = v == 5 ? color(~phase[5:2], 16'hfe26) : v >= 11 ? color(~phase[5:2], 16'hff18) : color(~phase[5:2], 16'hfc43);
            if (v >= 6 && v <= 8 && u >= 16 && u <= 18)
                pixel_bit = (u == 18 && v != 6) || frame[6:1] == 31 ? color(~phase[5:2], 16'h10e6) : color(~phase[5:2], 16'hffff);
            if (v == 9 && u >= 20) pixel_bit = color(~phase[5:2], 16'h10e6);
            if (mouth && v == 10 && u >= 20 && u <= 21) pixel_bit = color(~phase[5:2], 16'hb10a);
            if ((v == 13 && (u == 10 || u == 15)) ||
                (v == 14 && (u == 9 || u == 16)) ||
                (v == 15 && ((u >= 8 && u <= 9) || (u >= 16 && u <= 18))))
                pixel_bit = color(~phase[5:2], 16'h10e6);
        end
        // The near arm crosses the flank. The far arm emerges behind the head.
        if ((v == 3 && (u == 1 || u == 3 || u == 5)) ||
            (v == 4 && u >= 2 && u <= 4) ||
            (v == 5 && (u == 3 || u == 4)) ||
            (v == 6 && (u == 5 || u == 6)) ||
            (v == 7 && (u == 7 || u == 8)) ||
            (v == 8 && (u == 9 || u == 10)) ||
            (v == 9 && (u == 11 || u == 12)) ||
            (v == 5 && u == 19) || (v == 4 && u == 20) ||
            (v == 3 && u == 21) ||
            (v == 2 && u >= 20 && u <= 22) ||
            (v == 1 && (u == 19 || u == 21 || u == 23)))
            pixel_bit = color(~phase[5:2], 16'h10e6);
    end

    wire drawing = state == DRAW;
    wire sending = drawing || state == RESTART ||
        (state == CONFIGURE && y == 0 && x < 8) ||
        ((state == RESET_LCD || state == WAKE) && origin && !phase[5]);

    // Register every output. Change MOSI and D/C at the falling SCK edge.
    always @(posedge clk) begin
        if (!rst_n) begin
            state <= 0;
            phase <= 0;
            x <= 0;
            y <= 0;
            frame <= 0;
            mouth <= 0;
            tft_rst_n <= 0;
            tft_cs_n <= 1;
            tft_sck <= 0;
            tft_mosi <= 0;
            tft_dc <= 0;
        end else if (ce) begin
            tft_rst_n <= state != 0;
            tft_cs_n <= !sending;
            tft_sck <= sending && phase[1];
            if (phase[1:0] == 0) begin
                tft_dc <= drawing || init_byte[8];
                tft_mosi <= drawing ? pixel_bit : init_byte[~phase[4:2]];
            end
            phase <= phase + 1'b1;
            if (state == RESTART && phase == 31) begin
                state <= DRAW;
                mouth <= singing;
                phase <= 0;
            end else if (&phase) begin
                x <= x + 1'b1;
                if (x == 159) begin
                    x <= 0;
                    y <= y + 1'b1;
                    if (y == 79) begin
                        y <= 0;
                        state <= drawing ? RESTART : state + 1'b1;
                        if (drawing) frame <= frame + 1'b1;
                    end
                end
            end
        end
    end
endmodule
`default_nettype wire
