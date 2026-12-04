`default_nettype none
// Write-only ILI9341, SPI mode 0. One enable every 62.5 ns.
// The LCD keeps the picture. The only storage here is scan/animation state.
module aquarium (
    input wire clk, ce, rst_n, singing,
    output reg tft_cs_n, tft_sck, tft_mosi, tft_dc
);
    localparam POWER=0, RESET_LCD=1, WAKE=2, CONFIGURE=3, DRAW=4, RESTART=5;
    (* fsm_encoding = "none" *) reg [2:0] state;
    reg [4:0] phase; // two ticks per bit, 16 bits per pixel
    reg [8:0] x;
    reg [7:0] y;
    reg [4:0] frame;
    reg mouth;
    wire origin = (x == 0 && y == 0);
    wire [3:0] address = {x[2:0],phase[4]};
    reg [8:0] init_byte; // {data/command, byte}
    always @* begin
        case (address)
            0:  init_byte = 9'h03a; // COLMOD
            1:  init_byte = 9'h155; // RGB565
            2:  init_byte = 9'h036; // MADCTL
            3:  init_byte = 9'h168; // landscape, BGR
            4:  init_byte = 9'h029; // DISPON
            5:  init_byte = 9'h02a; // columns 0..319
            8:  init_byte = 9'h101;
            9:  init_byte = 9'h13f;
            10: init_byte = 9'h02b; // pages 0..239
            14: init_byte = 9'h1ef;
            15: init_byte = 9'h02c; // RAMWR
            default: init_byte = 9'h100;
        endcase
        case (state)
            RESET_LCD: init_byte = 9'h001;
            WAKE:      init_byte = 9'h011;
            RESTART:   init_byte = 9'h02c;
            default: ;
        endcase
    end

    // An 8x8 block is one pixel of the illustration. The fish has the
    // silhouette and little legs of the metal artwork in macros/draw_fish.py.
    wire [5:0] col = x[8:3];
    wire [4:0] row = y[7:3];
    wire [3:0] swim = frame[3:0] ^ {4{frame[4]}};
    wire [5:0] u = col - {2'b0,swim};
    wire [4:0] v = row - {4'b0,frame[2]^frame[1]};
    wire [4:0] rise = row + frame;
    // Select the transmitted bit of each constant before compositing.
    function automatic color(input [3:0] bit_index, input [15:0] rgb);
        color = rgb[bit_index];
    endfunction
    reg pixel_bit;
    always @* begin
        // Water, sand, kelp and two staggered columns of bubbles.
        pixel_bit = row < 8 ? color(~phase[4:1], 16'h0557) : row < 16 ? color(~phase[4:1], 16'h0434) : color(~phase[4:1], 16'h02f0);
        if (row >= 27) pixel_bit = row == 27 ? color(~phase[4:1], 16'hfeaf) : color(~phase[4:1], 16'he50b);
        if (row >= 21 && row < 28 && (col == 2 || col == 37))
            pixel_bit = color(~phase[4:1], 16'h0590);
        if (row >= 23 && row < 27 && (col == 3 || col == 36) && row[0])
            pixel_bit = color(~phase[4:1], 16'h07b2);
        if (row < 26 && ((col == 5 && rise[3:0] == 0) ||
                         (col == 33 && rise[3:0] == 8)))
            pixel_bit = color(~phase[4:1], 16'hbfff);
        if (u >= 2 && u < 23) begin
            if ((v == 7 && u >= 12 && u <= 13) ||
                (v == 8 && u >= 11 && u <= 14)) pixel_bit = color(~phase[4:1], 16'heb23);
            if (u < 7 && (v == 13 || (u <= 4 && v >= 12 && v <= 14) ||
                (u == 2 && (v == 11 || v == 15) && frame[0]))) pixel_bit = color(~phase[4:1], 16'heb23);
            if ((v >= 9 && v <= 16 && u >= 9 && u <= 18) ||
                (v >= 10 && v <= 15 && u >= 8 && u <= 20) ||
                (v >= 11 && v <= 14 && u >= 7 && u <= 21) ||
                (v == 13 && u >= 5))
                pixel_bit = v == 9 ? color(~phase[4:1], 16'hfe26) : v >= 15 ? color(~phase[4:1], 16'hff18) : color(~phase[4:1], 16'hfc43);
            if (v >= 10 && v <= 12 && u >= 16 && u <= 18)
                pixel_bit = (u == 18 && v != 10) || frame == 15 ? color(~phase[4:1], 16'h10e6) : color(~phase[4:1], 16'hffff);
            if (v == 13 && u >= 20) pixel_bit = color(~phase[4:1], 16'h10e6);
            if (mouth && v == 14 && u >= 20 && u <= 21) pixel_bit = color(~phase[4:1], 16'hb10a);
            if ((v == 13 || v == 14) && u >= 10 && u <= 12) pixel_bit = color(~phase[4:1], 16'heb23);
            if ((v == 17 && (u == 10 || u == 15)) ||
                (v == 18 && (u == 9 || u == 16)) ||
                (v == 19 && ((u >= 8 && u <= 9) || (u >= 16 && u <= 18))))
                pixel_bit = color(~phase[4:1], 16'h10e6);
        end
    end

    wire drawing = state == DRAW;
    wire sending = drawing || state == CONFIGURE || state == RESTART ||
        ((state == RESET_LCD || state == WAKE) && origin && !phase[4]);

    // Register every output. MOSI and D/C change on falling SCK only.
    // A blank scan doubles as a 153.6 ms delay, including after SWRESET
    // and SLPOUT. No separate long delay counter or derived clock.
    always @(posedge clk) begin
        if (!rst_n) begin
            state <= POWER;
            phase <= 0;
            x <= 0;
            y <= 0;
            frame <= 0;
            mouth <= 0;
            tft_cs_n <= 1;
            tft_sck <= 0;
            tft_mosi <= 0;
            tft_dc <= 0;
        end else if (ce) begin
            tft_cs_n <= !sending;
            tft_sck <= sending && phase[0];
            if (!phase[0]) begin
                tft_dc <= drawing || init_byte[8];
                tft_mosi <= drawing ? pixel_bit : init_byte[~phase[3:1]];
            end
            phase <= phase + 1'b1;
            if ((state == CONFIGURE && address == 15 && &phase[3:0]) ||
                (state == RESTART && phase == 15)) begin
                state <= DRAW;
                mouth <= singing;
                phase <= 0;
                x <= 0;
            end else if (&phase) begin
                x <= x + 1'b1;
                if (x == 319) begin
                    x <= 0;
                    y <= y + 1'b1;
                    if (y == 239) begin
                        y <= 0;
                        state <= state + 1'b1;
                        if (drawing) frame <= frame + 1'b1;
                    end
                end
            end
        end
    end
endmodule
`default_nettype wire
