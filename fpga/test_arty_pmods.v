`timescale 1ns/1ps
module test_arty_pmods;
    reg clk = 0;
    always #5 clk = ~clk;

    reg [3:0] btn = 0, sw = 0;
    reg [7:0] jb = 0, muse_jb = 0;
    wire local_audio, dip_audio, muse_audio;
    wire [7:0] local_led, dip_led, muse_led;
    arty_top local_controls (.clk100(clk), .btn(btn), .sw(sw), .jb(jb),
                             .ja7_audio(local_audio), .jc(local_led));
    arty_top #(.USE_DIP_PMOD(1)) dip_controls (
        .clk100(clk), .btn(btn), .sw(sw), .jb(jb),
        .ja7_audio(dip_audio), .jc(dip_led));
    arty_top #(.USE_DIP_PMOD(1), .MUSELAB_PMODS(1)) muselab (
        .clk100(clk), .btn(btn), .sw(sw), .jb(muse_jb),
        .ja7_audio(muse_audio), .jc(muse_led));

    reg [6:0] digits [0:12];
    integer n;
    time first_edge;
    initial begin
        // Human input changes are deliberately offset from the FPGA clock edges.
        #103;
        if ({local_led,dip_led} !== 0 || muse_led !== 8'hff || muse_audio !== 0)
            $fatal(1, "Expected silent and blank after reset");
        digits[0]=7'h3f; digits[1]=7'h06; digits[2]=7'h5b; digits[3]=7'h4f;
        digits[4]=7'h66; digits[5]=7'h6d; digits[6]=7'h7d; digits[7]=7'h07;
        digits[8]=7'h7f; digits[9]=7'h6f; digits[10]=7'h77; digits[11]=7'h7c;
        digits[12]=7'h39;
        for (n=0; n<16; n=n+1) begin
            jb = 8'h80 | (n << 2);
            muse_jb = 8'h08;        // S8, physical JB4, selects preview.
            muse_jb[7:6] = n[1:0];  // S4/S3 on JB10/JB9.
            muse_jb[1:0] = n[3:2];  // S6/S5 on JB2/JB1.
            #100;
            if (dip_led !== {1'b0,digits[n>12 ? 12 : n]} || local_led !== 0)
                $fatal(1,"Incorrect JC display for DIP magnitude %0d",n);
            if (muse_led[7:4] !== ~dip_led[3:0] || muse_led[3:0] !== ~dip_led[7:4])
                $fatal(1,"Incorrect MuseLab physical JC pins for magnitude %0d",n);
        end

        jb = 0; muse_jb = 0;
        #10100000; // allow full 10 ms release debounce after configuration
        jb = 8'h01;
        muse_jb = 8'h10; // S1 on physical JB7 cues the MuseLab build.
        #9000000;
        if (dip_audio !== 0 || muse_audio !== 0) $fatal(1,"DIP cue bypassed debounce");
        @(posedge dip_audio);
        first_edge = $time;
        #1;
        if (dip_led !== {1'b1,7'h79} || local_audio !== 0)
            $fatal(1,"DIP cue should show E on JC and play only on its JA7");
        if (muse_led !== 8'h60 || muse_audio !== 1)
            $fatal(1,"MuseLab opening E should light D0, D3-D6 and D7 while JA7 is high");
        @(negedge dip_audio);
        if ($time-first_edge != 1517000) $fatal(1,"Unexpected E4 half-period");
        #1;
        if (dip_led[7] !== 0) $fatal(1,"JC LED7 should follow JA7");
        if (muse_led !== 8'h68 || muse_audio !== 0)
            $fatal(1,"MuseLab D7 on JC4 should go dark on the falling edge of JA7");

        btn[1]=1;
        #100;
        if ({local_led,dip_led} !== 0 || muse_led !== 8'hff || muse_audio !== 0)
            $fatal(1,"BTN1 failed to silence and blank");
        jb=0; muse_jb=0; btn=0;
        #10100000;
        btn[0]=1;
        @(posedge local_audio);
        #1;
        if (local_led !== {1'b1,7'h79} || dip_audio !== 0 || muse_audio !== 0)
            $fatal(1,"Onboard cue should play E4 only in onboard mode");
        $display("PASS: JA7 audio, both Arty control modes and active-high/active-low JC displays");
        $finish;
    end

    initial begin
        #60000000;
        $fatal(1,"Timed out waiting for cue or audio transition");
    end
endmodule
