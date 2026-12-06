`timescale 1ps/1ps
// Run from the repository root. +dump saves consecutive wire-order frames
// in build/aquarium.rgb565. +frames=N requests at least two frames.
module test_aquarium;
    localparam PIXELS = 160 * 80;
    localparam time HALF_SCK = 125000, MIN_WAIT = 120_000_000_000;
    reg clk = 0, ce = 1, rst_n = 0, singing = 0;
    wire cs_n, sck, mosi, dc, tft_rst_n;
    aquarium dut (
        .clk(clk), .ce(ce), .rst_n(rst_n), .singing(singing),
        .tft_rst_n(tft_rst_n), .tft_cs_n(cs_n), .tft_sck(sck), .tft_mosi(mosi), .tft_dc(dc)
    );
    // One enabled clock per 16 MHz tick, except for a deliberate pause.
    always #31250 clk = ~clk;

    // Each entry contains D/C followed by the eight bits on MOSI.
    reg [8:0] init [0:18];
    integer frames, fd = 0;
    integer cmd = 0, bits = 0, frame = 0, pixel = 0, changed = 0;
    reg [7:0] shift, high_byte;
    reg [15:0] previous [0:PIXELS-1];
    // Independent triangular paths in physical pixels, including both
    // copies of each endpoint at frames 63/64 and 127/0.
    integer dx, dy, sx, sy;
    reg [15:0] rgb;
    reg low_next = 0, paused = 0;
    reg [4:0] held;
    time wait_start, last_rise;
    initial begin
        init[0] = 9'h001; init[1] = 9'h011;
        init[2] = 9'h03a; init[3] = 9'h105;
        init[4] = 9'h036; init[5] = 9'h178;
        init[6] = 9'h021; init[7] = 9'h029;
        init[8] = 9'h02a; init[9] = 9'h100; init[10] = 9'h101;
        init[11] = 9'h100; init[12] = 9'h1a0;
        init[13] = 9'h02b; init[14] = 9'h100; init[15] = 9'h11a;
        init[16] = 9'h100; init[17] = 9'h169;
        init[18] = 9'h02c;
        if (!$value$plusargs("frames=%d", frames)) frames = 2;
        if (frames < 2) $fatal(1, "Need at least two frames");
        if ($test$plusargs("dump")) begin
            fd = $fopen("build/aquarium.rgb565", "wb");
            if (!fd) $fatal(1, "Cannot open build/aquarium.rgb565");
        end
        repeat (4) @(negedge clk);
        if ({tft_rst_n, cs_n, sck} !== 3'b010) $fatal(1, "SPI active during reset");
        wait_start = $time;
        rst_n = 1;
        @(posedge tft_rst_n);
        // Reset is deasserted on the falling edge of the test clock.
        if ($time - wait_start + 31250 < 51_200_000_000)
            $fatal(1, "LCD hardware reset shorter than 51.2 ms");
        wait_start = $time;
        wait (cmd == 2 && bits == 3);
        @(negedge clk);
        held = {tft_rst_n, cs_n, sck, mosi, dc};
        ce = 0;
        repeat (7) begin
            @(negedge clk);
            if ({tft_rst_n, cs_n, sck, mosi, dc} !== held) $fatal(1, "Pins changed with CE low");
        end
        paused = 1;
        ce = 1;
    end

    always @(posedge cs_n)
        if (rst_n && (bits != 0 || sck !== 0)) $fatal(1, "CS released mid-transfer");

    always @(negedge sck)
        if (rst_n && $time - last_rise < HALF_SCK) $fatal(1, "Short SCK high pulse");

    // Mode 0 samples MSB first on rising edges. The next RAMWR proves the
    // preceding frame contained exactly 12,800 complete RGB565 words.
    always @(posedge sck) begin
        if (!rst_n || tft_rst_n !== 1'b1 || !ce || cs_n !== 0) $fatal(1, "Unexpected SCK edge");
        if (bits != 0 && $time - last_rise != 2*HALF_SCK && !paused)
            $fatal(1, "Expected 4 MHz SCK within a byte");
        paused = 0;
        last_rise = $time;
        if (cmd < 3 && bits == 0 && $time - wait_start < MIN_WAIT)
            $fatal(1, "Less than 120 ms before command %0d", cmd);
        if (frame == 0 && cmd == 18 && bits == 0 && $time - wait_start < 100_000_000_000)
            $fatal(1, "Less than 100 ms before first RAMWR");
        if (dc !== ((cmd < 19) ? init[cmd][8] : 1'b1))
            $fatal(1, "Wrong D/C at command %0d frame %0d pixel %0d", cmd, frame, pixel);
        if (^mosi === 1'bx) $fatal(1, "Unknown MOSI");
        shift = {shift[6:0], mosi};
        bits = bits + 1;
        if (bits == 8) begin
            bits = 0;
            if (cmd < 19) begin
                if (shift !== init[cmd][7:0])
                    $fatal(1, "Byte %0d expected %02x got %02x", cmd, init[cmd][7:0], shift);
                wait_start = $time;
                cmd = cmd + 1;
                if (frame == frames) begin
                    if (fd) $fclose(fd);
                    if (!changed) $fatal(1, "First two frames are identical");
                    $display("PASS: reset, CE, SPI setup, %0d frames, %0d pixels changed in frame 2", frames, changed);
                    $finish;
                end
            end else begin
                if (fd) $fwrite(fd, "%c", shift);
                if (!low_next) high_byte = shift;
                else begin
                    if (pixel == 0 && {high_byte, shift} !== 16'h0557)
                        $fatal(1, "Expected sky blue in RGB565 wire order");
                    if ((pixel == 72*160 && {high_byte, shift} !== 16'hfeaf) ||
                        (pixel == 76*160 && {high_byte, shift} !== 16'he50b))
                        $fatal(1, "Unexpected sand color in frame %0d", frame);
                    if ((pixel == 52*160+4 && {high_byte, shift} !== 16'h0590) ||
                        (pixel == 52*160+148 && {high_byte, shift} !== 16'h07b2))
                        $fatal(1, "Missing kelp in frame %0d", frame);
                    if (pixel == 0) begin
                        // Change mid-draw. Frame 0 stays closed, then sing
                        // for eight frames and rest for eight.
                        singing = (frame % 16 < 8);
                        dx = frame % 128;
                        if (dx >= 64) dx = 127 - dx;
                        dy = (frame / 4) % 8;
                        if (dy >= 4) dy = 7 - dy;
                    end
                    sx = pixel % 160 - dx;
                    // On the return swim, reflect the fish within columns
                    // 4..95 including the hands. Check kelp in screen coordinates.
                    if (frame % 128 >= 64) sx = 99 - sx;
                    sy = pixel / 160 - dy;
                    rgb = {high_byte, shift};
                    // Raised palms and the near shoulder turn with Steve.
                    if (((sy >= 24 && sy < 28 && sx >= 20 && sx < 32) ||
                         (sy >= 16 && sy < 20 && sx >= 80 && sx < 92) ||
                         (sy >= 36 && sy < 40 && sx >= 44 && sx < 52)) &&
                        rgb !== 16'h10e6)
                        $fatal(1, "Missing arm in frame %0d at local (%0d,%0d)", frame, sx, sy);
                    // Check both sides of every edge, including the first
                    // and last pixel of the moving highlight and lips.
                    if ((rgb == 16'hfe26) != (sx >= 36 && sx < 76 && sy >= 20 && sy < 24))
                        $fatal(1, "Body edge in frame %0d at local (%0d,%0d)", frame, sx, sy);
                    if (sy >= 36 && sy < 40 && sx >= 79 && sx <= 92 &&
                        (rgb == 16'h10e6) != (sx >= 80 && sx < 92))
                        $fatal(1, "Lip edge in frame %0d at local (%0d,%0d)", frame, sx, sy);
                    if ((rgb == 16'hb10a) != (frame > 0 && (frame-1) % 16 < 8 &&
                        sx >= 80 && sx < 88 && sy >= 40 && sy < 44))
                        $fatal(1, "Open mouth in frame %0d at local (%0d,%0d)", frame, sx, sy);
                    if (sx >= 80 && sx < 88 && sy >= 40 && sy < 44 &&
                        rgb != 16'hb10a && rgb != 16'hfc43)
                        $fatal(1, "Missing mouth in frame %0d", frame);
                    if (frame == 0) previous[pixel] = {high_byte, shift};
                    if (frame == 1 && previous[pixel] != {high_byte, shift})
                        changed = changed + 1;
                    pixel = pixel + 1;
                    if (pixel == PIXELS) begin
                        pixel = 0;
                        frame = frame + 1;
                        cmd = 18;
                    end
                end
                low_next = !low_next;
            end
        end
    end

    initial begin
        #1;
        #(1_000_000_000_000 + frames * 300_000_000_000);
        $fatal(1, "Timeout at command %0d frame %0d pixel %0d", cmd, frame, pixel);
    end
endmodule
