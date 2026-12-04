`timescale 1ps/1ps
// Run from the repository root. +dump saves consecutive wire-order frames
// in build/aquarium.rgb565. +frames=N requests at least two frames.
module test_aquarium;
    localparam PIXELS = 320 * 240;
    localparam time HALF_SCK = 62500, MIN_WAIT = 120_000_000_000;
    reg clk = 0, ce = 1, rst_n = 0, singing = 0;
    wire cs_n, sck, mosi, dc;
    aquarium dut (
        .clk(clk), .ce(ce), .rst_n(rst_n), .singing(singing),
        .tft_cs_n(cs_n), .tft_sck(sck), .tft_mosi(mosi), .tft_dc(dc)
    );
    // One enabled clock per 16 MHz tick, except for a deliberate pause.
    always #31250 clk = ~clk;

    // Each entry contains D/C followed by the eight bits on MOSI.
    reg [8:0] init [0:17];
    integer frames, fd = 0;
    integer cmd = 0, bits = 0, frame = 0, pixel = 0, changed = 0;
    reg [7:0] shift, high_byte;
    reg [15:0] previous [0:PIXELS-1];
    reg low_next = 0, paused = 0;
    reg [3:0] held;
    time wait_start, last_rise;
    initial begin
        init[0] = 9'h001; init[1] = 9'h011;
        init[2] = 9'h03a; init[3] = 9'h155;
        init[4] = 9'h036; init[5] = 9'h168;
        init[6] = 9'h029;
        init[7] = 9'h02a; init[8] = 9'h100; init[9] = 9'h100;
        init[10] = 9'h101; init[11] = 9'h13f;
        init[12] = 9'h02b; init[13] = 9'h100; init[14] = 9'h100;
        init[15] = 9'h100; init[16] = 9'h1ef;
        init[17] = 9'h02c;
        if (!$value$plusargs("frames=%d", frames)) frames = 2;
        if (frames < 2) $fatal(1, "Need at least two frames");
        if ($test$plusargs("dump")) begin
            fd = $fopen("build/aquarium.rgb565", "wb");
            if (!fd) $fatal(1, "Cannot open build/aquarium.rgb565");
        end
        repeat (4) @(negedge clk);
        if ({cs_n, sck} !== 2'b10) $fatal(1, "SPI active during reset");
        wait_start = $time;
        rst_n = 1;
        wait (cmd == 2 && bits == 3);
        @(negedge clk);
        held = {cs_n, sck, mosi, dc};
        ce = 0;
        repeat (7) begin
            @(negedge clk);
            if ({cs_n, sck, mosi, dc} !== held) $fatal(1, "Pins changed with CE low");
        end
        paused = 1;
        ce = 1;
    end

    always @(posedge cs_n)
        if (rst_n && (bits != 0 || sck !== 0)) $fatal(1, "CS released mid-transfer");

    always @(negedge sck)
        if (rst_n && $time - last_rise < HALF_SCK) $fatal(1, "Short SCK high pulse");

    // Mode 0 samples MSB first on rising edges. The next RAMWR proves the
    // preceding frame contained exactly 76,800 complete RGB565 words.
    always @(posedge sck) begin
        if (!rst_n || !ce || cs_n !== 0) $fatal(1, "Unexpected SCK edge");
        if (bits != 0 && $time - last_rise != 2*HALF_SCK && !paused)
            $fatal(1, "Expected 8 MHz SCK within a byte");
        paused = 0;
        last_rise = $time;
        if (cmd < 3 && bits == 0 && $time - wait_start < MIN_WAIT)
            $fatal(1, "Less than 120 ms before command %0d", cmd);
        if (dc !== ((cmd < 18) ? init[cmd][8] : 1'b1))
            $fatal(1, "Wrong D/C at command %0d frame %0d pixel %0d", cmd, frame, pixel);
        if (^mosi === 1'bx) $fatal(1, "Unknown MOSI");
        shift = {shift[6:0], mosi};
        bits = bits + 1;
        if (bits == 8) begin
            bits = 0;
            if (cmd < 18) begin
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
                    // Sample the same mouth cell as Steve moves one block right.
                    if (frame < 2 && pixel == 112*320 + 160 + frame*8 &&
                        {high_byte, shift} !== (frame ? 16'hb10a : 16'hfc43))
                        $fatal(1, "Unexpected mouth color in frame %0d", frame);
                    if (frame == 0) previous[pixel] = {high_byte, shift};
                    if (frame == 1 && previous[pixel] != {high_byte, shift})
                        changed = changed + 1;
                    pixel = pixel + 1;
                    if (pixel == PIXELS) begin
                        pixel = 0;
                        frame = frame + 1;
                        singing = ~singing;
                        cmd = 17;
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
