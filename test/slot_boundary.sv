// SPDX-License-Identifier: Apache-2.0
`default_nettype none
`timescale 1ns/1ps

module slot_boundary;
    integer delay_ns = 35;
    initial if ($value$plusargs("delay_ns=%d", delay_ns)) $display("MISO delay %0d ns", delay_ns);
    localparam FRAMES = 65760;
    reg [31:0] flash [0:FRAMES];  // Slot 62 through the stop word in slot 63.
    reg clk = 0, rst_n = 0, start = 0, miso = 0;
    always #31.25 clk = ~clk;
    wire [7:0] out, bus, oe;
    wire cs_n = bus[0], sck = bus[3];
    tt_um_tanyanquan_le_poisson_steve dut (
        .clk(clk), .rst_n(rst_n), .ena(1'b1),
        .ui_in({6'd62, 1'b1, start}), .uo_out(out),
        .uio_in({5'b0, miso, 2'b0}), .uio_out(bus), .uio_oe(oe)
    );

    // Mode 0. The falling edge after the last address bit launches bit 31.
    integer edges = 0;
    reg [31:0] command = 0;
    always @(posedge sck) begin
        if (cs_n !== 0) $fatal(1, "SCK active outside read");
        edges = edges + 1;
        if (edges <= 32) command = {command[30:0], bus[1]};
        if (edges == 32 && command !== 32'h03f80000)
            $fatal(1, "Bad read command or address %08x", command);
    end
    always @(negedge sck)
        if (edges >= 32 && edges < 32*(FRAMES+2))
            miso <= #(delay_ns) flash[edges/32-1][31-edges%32];

    always @(negedge clk)
        if (rst_n && (oe !== 8'hfb || bus[7:4] !== 4'hf))
            $fatal(1, "Bad flash pin directions or inactive selects");

    integer fd, frame, cycle, width;
    initial begin
        fd = $fopen("clip.bin", "rb");
        if (!fd || $fread(flash, fd) != 4*(FRAMES+1)) $fatal(1, "Bad clip");
        $fclose(fd);
        repeat (4) @(negedge clk);
        rst_n = 1;
        repeat (4) @(negedge clk);
        start = 1;
        repeat (3) @(negedge clk);
        if (cs_n !== 0) $fatal(1, "Missing slot 62 cue");
        start = 0;  // One pass across both slots.
        // 32 command bits, 32 data bits, then one cycle to load the frame.
        repeat (128) begin
            @(negedge clk);
            if (cs_n !== 0 || out !== 0) $fatal(1, "Unexpected startup pins");
        end
        for (frame = 0; frame < FRAMES; frame = frame+1) begin
            width = flash[frame][23:16];
            if (width > 80 || flash[frame][24] !== 1 || flash[frame][15:0] !== 1)
                $fatal(1, "Invalid PWM word at frame %0d", frame);
            for (cycle = 0; cycle < 80; cycle = cycle+1) begin
                @(negedge clk);
                if (cs_n !== 0 || out !== {cycle < width, (7'd1 << (frame / 20000))})
                    $fatal(1, "Frame %0d cycle %0d width %0d got %h CS# %b",
                           frame, cycle, width, out, cs_n);
            end
        end
        repeat (160) begin
            @(negedge clk);
            if (out !== 0 || cs_n !== 1 || sck !== 0 || edges != 32*(FRAMES+2))
                $fatal(1, "Expected idle after stop with start released");
        end
        $display("PASS: slots 62 to 63, %0d PWM frames, %0d clocks, %0d ns MISO delay",
                 FRAMES, FRAMES*80, delay_ns);
        $finish;
    end
endmodule
