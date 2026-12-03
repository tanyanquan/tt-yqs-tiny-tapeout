`timescale 1ns/1ps
// Answer one real 03h transaction at the expected address with E4 for 6 ms
// followed by a terminator. Drive the flash's MISO pin only while selected.
module test_flash #(parameter [5:0] SONG = 0) (
    input wire cs_n, sclk, mosi, output wire miso
);
    reg [31:0] command;
    reg [63:0] data;
    reg [7:0] count;
    reg do_bit;
    assign miso = cs_n ? 1'bz : do_bit;
    always @(negedge cs_n) begin
        count = 0;
        data = {3'd5, 13'd1517, 16'd6, 32'd0};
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
            do_bit = data[63];
            data = {data[62:0], 1'b1};
        end
    end
endmodule

// Sample JA7 one nanosecond after each 1 MHz tick. The integrated falling
// ramp must have emitted floor(n * (3034 - n - 1) / 3034) pulses by tick n.
module e4_monitor(input wire audio);
    task check_first_half;
        integer n, pulses;
        begin
            pulses = 0;
            for (n = 1; n <= 1517; n = n + 1) begin
                #1000;
                pulses = pulses + audio;
                if (pulses !== n * (3033 - n) / 3034)
                    $fatal(1, "%m wrong triangle pulse count at E4 tick %d", n);
            end
        end
    endtask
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
    test_flash #(.SONG(SONG)) flash (
        .cs_n(!flash_connected || jd[0]), .sclk(jd[3]), .mosi(jd[1]), .miso(jd[2])
    );
    always @(jd) begin
        if (watch_empty_jd && jd !== 8'b11110z01)
            $fatal(1, "%m built-in song accessed the empty JD header");
    end

    e4_monitor monitor(audio);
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
        monitor.check_first_half();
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
        monitor.check_first_half();
        if (jc !== (MUSELAB ? 8'h68 : 8'h79))
            $fatal(1, "%m wrong D7 polarity or header pin");
        @(posedge jd[0]);
        if ($time-note_start != (FAST ? 3000000 : 6000000))
            $fatal(1, "%m wrong song duration");
        #200000;
        if (audio !== 0 || jd !== 8'b11110z01 || jc !== (MUSELAB ? 8'hff : 0))
            $fatal(1, "%m held start should leave song idle");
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
        #55000000;
        $fatal(1, "Timed out waiting for built-in or SPI playback");
    end
endmodule
