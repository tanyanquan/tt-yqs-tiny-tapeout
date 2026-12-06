`timescale 1ns/1ps
// Icarus model for this board's 100 MHz -> 80 MHz clock configuration.
// Vivado builds use the actual 7-series primitives.
`ifdef __ICARUS__
module MMCME2_BASE #(
    parameter real CLKIN1_PERIOD = 0, CLKFBOUT_MULT_F = 0, CLKOUT0_DIVIDE_F = 0,
    parameter integer DIVCLK_DIVIDE = 0
) (
    input wire CLKIN1, CLKFBIN, RST, PWRDWN,
    output wire CLKFBOUT, output reg CLKOUT0 = 0, LOCKED = 0
);
    assign CLKFBOUT = CLKIN1;
    always #(CLKIN1_PERIOD * DIVCLK_DIVIDE * CLKOUT0_DIVIDE_F / (2 * CLKFBOUT_MULT_F))
        CLKOUT0 = ~CLKOUT0;
    initial begin
        repeat (12) @(posedge CLKIN1);
        LOCKED = 1;
    end
endmodule

module BUFG(input wire I, output wire O);
    assign O = I;
endmodule
`endif

// Answer one real 03h transaction with E4 for 40 units (6.4 ms or 3.2 ms)
// followed by a terminator. Drive the flash's MISO pin only while selected.
module test_flash #(parameter [5:0] SONG = 0, parameter PWM_WIDTH = 0) (
    input wire cs_n, sclk, mosi, output wire miso
);
    reg [31:0] command;
    reg [95:0] data;
    reg [7:0] count;
    reg do_bit;
    assign miso = cs_n ? 1'bz : do_bit;
    always @(negedge cs_n) begin
        count = 0;
        data = {3'd5, 13'd1517, 16'd40, 64'd0};
        if (PWM_WIDTH != 0)
            data[63:32] = {7'h77, 1'b1, PWM_WIDTH[7:0], 16'd1};
        do_bit = 0;
    end
    always @(posedge sclk) begin
        if (!cs_n) begin
            if (count < 32) begin
                command = {command[30:0], mosi};
                if (count == 31 && command !== {8'h03, SONG, 18'd0})
                    $fatal(1, "%m unexpected read command or address %08x", command);
            end
            count = count + 1'b1;
        end
    end
    always @(negedge sclk) begin
        if (!cs_n && count >= 32) begin
            do_bit = data[95];
            data = {data[94:0], 1'b1};
        end
    end
endmodule

module check_arty_profile #(parameter PROFILE = 0) (
    input wire clk, output reg done = 0
);
    localparam HAS_DIP = PROFILE != 0;
    localparam MUSELAB = PROFILE == 2;
    localparam [5:0] SONG = HAS_DIP ? 6'd45 : 6'd11;
    localparam FAST = PROFILE != 1;
    reg [3:0] btn = 0, sw = 0;
    reg [7:0] dip = 0;
    // Treat the bench switches as labelled on the modules. For the asymmetric
    // song pattern (45), S3/S5/S6/S8 are on: JB9, JB1, JB2 and JB4.
    wire [7:0] jb = MUSELAB ? {dip[3:0], dip[7:4]} : dip;
    wire audio;
    wire [7:0] jc;
    tri [7:0] jd;
    arty_top #(.USE_DIP_PMOD(HAS_DIP), .MUSELAB_PMODS(MUSELAB)) dut (
        .clk100(clk), .btn(btn), .sw(sw), .jb(jb),
        .ja7_audio(audio), .jc(jc), .jd(jd)
    );
    reg flash_connected = 0, watch_empty_jd = 0;
    test_flash #(.SONG(SONG), .PWM_WIDTH(FAST ? 20 : 40)) flash (
        .cs_n(!flash_connected || jd[0]), .sclk(jd[3]), .mosi(jd[1]), .miso(jd[2])
    );
    always @(jd) begin
        if (watch_empty_jd && jd !== 8'b11110z01)
            $fatal(1, "%m built-in song accessed the empty JD header");
    end

    time note_start;
    initial begin
        #103;
        if (jd !== 8'b11110z01 || audio !== 0 || jc !== (MUSELAB ? 8'hff : 0))
            $fatal(1, "%m incorrect idle PMOD levels");
        // All selector bits are zero. Leave JD MISO floating for the built-in cue.
        watch_empty_jd = 1;
        #10100000;
        if (HAS_DIP) dip[0] = 1; else btn[0] = 1;
        @(posedge audio);
        note_start = $time;
        #1;
        if (jc !== (MUSELAB ? 8'h60 : 8'hf9) || jd !== 8'b11110z01)
            $fatal(1, "%m expected Steve's opening E4 with JD unplugged");
        @(negedge audio);
        if ($time-note_start != 1517000)
            $fatal(1, "%m wrong built-in E4 pitch on JA7");
        #1;
        if (jc !== (MUSELAB ? 8'h68 : 8'h79))
            $fatal(1, "%m wrong built-in E4 display on JC");
        btn = 4'b0010;
        dip = 0;
        #100;
        if (audio !== 0 || jc !== (MUSELAB ? 8'hff : 0))
            $fatal(1, "%m reset must silence the built-in song and blank the LEDs");
        watch_empty_jd = 0;
        flash_connected = 1;
        btn = 0;
        sw = SONG[3:0];
        dip = {SONG, FAST, 1'b0};
        btn[2] = FAST;
        #10100000;
        if (HAS_DIP) dip[0] = 1; else btn[0] = 1;
        #9000000;
        if (jd[0] !== 1) $fatal(1, "%m cue bypassed debounce");
        @(negedge jd[0]);
        if (jd[7:4] !== 4'hf) $fatal(1, "%m RAM select or flash mode pins wrong");
        @(posedge audio);
        note_start = $time;
        #1;
        if (jc !== (MUSELAB ? 8'h60 : 8'hf9))
            $fatal(1, "%m opening E4 not indicated on JC physical pins");
        @(negedge audio);
        if ($time-note_start != 1517000) $fatal(1, "%m wrong pitch on JA7");
        #1;
        if (jc !== (MUSELAB ? 8'h68 : 8'h79))
            $fatal(1, "%m wrong D7 polarity or header pin");
        // The same transaction switches from E4 to one PWM frame. The LED
        // letter changes at the boundary, even when JA7 was already high.
        wait (jc === (MUSELAB ? 8'h80 : 8'hf7));
        if ($time-note_start != (FAST ? 3200000 : 6400000))
            $fatal(1, "%m wrong song duration");
        note_start = $time;
        @(negedge audio);
        if ($time-note_start != (FAST ? 1250 : 2500))
            $fatal(1, "%m wrong PWM high time");
        @(posedge jd[0]);
        if ($time-note_start != (FAST ? 5000 : 10000))
            $fatal(1, "%m wrong PWM frame length");
        // A held cue must read the same address again and restart on E4.
        @(negedge jd[0]);
        @(posedge audio);
        #1;
        if (jc !== (MUSELAB ? 8'h60 : 8'hf9))
            $fatal(1, "%m repeat did not start on E4");
        btn[1] = 1;
        #100;
        btn[1] = 0;
        #10100000;
        if (audio !== 0 || jd !== 8'b11110z01 || jc !== (MUSELAB ? 8'hff : 0))
            $fatal(1, "%m start held through reset must stay idle");
        done = 1;
    end
endmodule

module test_arty_pmods;
    reg clk = 0;
    always #5 clk = ~clk;
    wire [2:0] done;
    check_arty_profile #(0) onboard(clk, done[0]);
    check_arty_profile #(1) generic_dip(clk, done[1]);
    check_arty_profile #(2) muselab(clk, done[2]);
    initial begin
        wait (&done);
        $display("PASS: all Arty profiles play built-in Steve with JD unplugged and external songs from JD");
        $finish;
    end
    initial begin
        #65000000;
        $fatal(1, "Timed out waiting for built-in or SPI playback");
    end
endmodule
