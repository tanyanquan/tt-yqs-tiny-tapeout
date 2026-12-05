`timescale 1ns/1ps
// Simulation only. Model the 7-series CCLK handoff, including delayed EOS.
module STARTUPE2 (
    output reg EOS = 0,
    output wire CFGCLK, CFGMCLK, PREQ,
    input wire CLK, GSR, GTS, KEYCLEARB, PACK,
    input wire USRCCLKO, USRCCLKTS, USRDONEO, USRDONETS
);
    initial #30000 EOS = 1;
    integer cycles = 0;
    always @(negedge USRCCLKO)
        if (EOS && !USRCCLKTS && cycles < 3)
            cycles <= cycles + 1;
    wire cclk = (cycles == 3) && !USRCCLKTS && USRCCLKO;
endmodule

module test_arty_onboard;
    reg clk = 0;
    always #5 clk = ~clk;
    reg [7:0] dip = 0;
    reg [3:0] btn = 0;
    wire audio, cs_n;
    wire [7:0] jc;
    tri [3:0] dq;
    arty_top #(.USE_DIP_PMOD(1), .MUSELAB_PMODS(1)) dut (
        .clk100(clk), .btn(btn), .sw(4'b0), .jb({dip[3:0], dip[7:4]}),
        .ja7_audio(audio), .jc(jc), .qspi_cs(cs_n), .qspi_dq(dq)
    );
    test_flash #(.SONG(16)) flash (
        .cs_n(cs_n), .sclk(dut.startup.cclk), .mosi(dq[0]), .miso(dq[1])
    );

    reg expect_read = 0;
    always @(negedge cs_n)
        if (!expect_read || dut.startup.cycles != 3 || dq[3:2] !== 2'b11)
            $fatal(1, "Unexpected flash selection or incomplete CCLK handoff");

    time note_start;
    initial begin
        #10100000;
        dip[0] = 1;
        @(posedge audio);
        #1;
        if (jc !== 8'h60 || cs_n !== 1) $fatal(1, "Slot 0 should open on E4");
        btn[1] = 1;
        dip = {6'd15, 2'b00};
        #100;
        btn[1] = 0;
        #10100000;
        dip[0] = 1;
        #10100000;
        // Turning S7 on while start stays high must not create a fresh cue.
        dip = {6'd16, 2'b01};
        #10100000;
        if (audio !== 0 || jc !== 8'hff) $fatal(1, "Reserved cue must stay silent");
        dip[0] = 0;
        #10100000;
        expect_read = 1;
        dip[0] = 1;
        @(negedge cs_n);
        @(posedge audio);
        note_start = $time;
        @(negedge audio);
        if ($time - note_start != 1517000) $fatal(1, "Wrong E4 half period");
        dip[1] = 1; // The next pass should resample S2.
        @(posedge cs_n);
        if ($time - note_start != 6400000) $fatal(1, "Wrong note duration");
        @(negedge cs_n);
        @(posedge audio);
        note_start = $time;
        // Changing to a reserved slot must block the next read, even if
        // the selector returns to a playable slot without releasing S1.
        dip = {6'd15, 2'b11};
        @(negedge audio);
        if ($time - note_start != 1517000) $fatal(1, "Repeat changed E4 pitch");
        @(posedge cs_n);
        if ($time - note_start != 3200000) $fatal(1, "Repeat did not sample S2");
        expect_read = 0;
        #1000;
        dip = {6'd16, 2'b11};
        #200000;
        if (audio !== 0 || jc !== 8'hff || cs_n !== 1)
            $fatal(1, "Reserved repeat must stay silent");
        $display("PASS: onboard CCLK handoff, Steve, reserved cue and repeat, slot 16 looping and speed");
        $finish;
    end
    initial #85000000 $fatal(1, "Onboard flash test timed out");
endmodule
