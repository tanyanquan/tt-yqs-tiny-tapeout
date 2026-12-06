// Inductive invariants for the ASIC wrapper (ce is tied high).
wire [7:0] age = (fast ? 8'd79 : 8'd159) - ticks_left;
// Count both edges of each remaining SPI bit, including the current bit.
wire [7:0] pending_edges = {2'b0, bit_index, 1'b0} + (sclk ? 8'd1 : 8'd2);
always @(posedge clk) begin
    assert (ce);
    // The record after the closing rest is the first all-zero word.
    assert ((steve_record[15:0] == 0) == (steve_index >= 38));
    assert (steve_index != 37 || steve_record == 32'd32381);
    assert (steve_index < 38 || steve_record == 0);
    if (!$initstate) begin
        if (!$past(rst_n) || $past(take_record && stop_record)) begin
            assert (state == IDLE && select_n && !active_event && !settling);
            assert (!sclk && !audio && segments == 0);
        end
        if ($past(rst_n && take_record && active_event && next_units == 0)) begin
            assert (!previous_start && state == IDLE);
            assert (cue == start);
        end else begin
            assert (previous_start == (!$past(rst_n) || $past(start)));
        end
        if ($past(rst_n)) begin
            // First low during the final rest and every subsequent high
            // reload the same 163,840-clock interval, even on its last tick.
            if ($past(active_event && select_n && steve_record == 0 &&
                      ((!settling && !start) || (settling && start)))) begin
                assert (settling && phase == 0 && age == 0);
                assert (units_left == (fast ? 16'd128 : 16'd64));
            end else if ($past(settling)) begin
                if ($past(phase == 15 && ticks_left == 0 && units_left == 1)) begin
                    assert (state == IDLE && !settling && !previous_start);
                end else begin
                    assert (settling && phase == $past(phase) + 4'd1);
                    if ($past(phase != 15)) begin
                        assert (ticks_left == $past(ticks_left) && units_left == $past(units_left));
                    end else if ($past(ticks_left != 0)) begin
                        assert (ticks_left == $past(ticks_left) - 1 && units_left == $past(units_left));
                    end else begin
                        assert (age == 0 && units_left == $past(units_left) - 1);
                    end
                end
            end else assert (!settling);
            if ($past(state == IDLE && (!start || previous_start)))
                assert (state == IDLE);
            if ($past(state == IDLE && start && !previous_start)) begin
                assert (fast == $past(double_speed));
                assert (select_n == ($past(song) == 0));
                assert (state == (select_n ? READY : COMMAND));
                assert (shift == {8'h03, $past(song), 18'b0});
            end else begin
                assert (fast == $past(fast));
                if (state != IDLE) assert (select_n == $past(select_n));
            end
            if ($past(active_event && !(step && ticks_left == 0 && units_left == 1)))
                assert (active_event && segments == $past(segments));
            if ($past(active_event && !event_ends)) begin
                assert (active_event && segments == $past(segments));
                assert (pwm == $past(pwm) && half_period == $past(half_period));
                if (pwm) assert (age == $past(age) + 1);
            end
            // Every external duration-one word is a PWM frame, including
            // both values of bit 24 and widths beyond the frame length.
            if ($past(take_record && !select_n && shift[15:0] == 1)) begin
                assert (active_event && pwm && age == 0);
                assert (segments == $past(shift[31:25]));
                assert (half_period == $past(shift[23:16]));
            end
            if ($past(take_record && next_units != 1)) assert (!pwm);
            if ($past(take_record && (next_units == 0 || next_units == 16'hffff)))
                assert (state == IDLE);
        end
        if (state == IDLE) assert (select_n && !active_event);
        if (settling) begin
            assert (active_event && select_n && steve_index == 38 && !cue);
            assert (units_left <= (fast ? 16'd128 : 16'd64));
            assert (ticks_left <= (fast ? 8'd79 : 8'd159));
        end
        if (select_n) assert (cs_n && !sclk && !shifting && !pwm);
        if (!shifting) assert (!sclk && bit_index == 31);
        if (active_event) begin
            assert (state == READY || state == RECEIVE);
            assert (units_left != 0);
            // Only a silent ROM event can precede the built-in terminator.
            if (select_n) begin
                assert (steve_index <= 38);
                if (steve_index == 38) assert (!sounding && !audio && segments == 0);
            end
            // Even the fastest frame has 16 clocks of prefetch margin.
            if (state == RECEIVE) assert (ticks_left >= pending_edges + 15);
            if (event_ends) assert (state == READY && take_record);
            if (pwm) begin
                assert (sounding && units_left == 1 && !select_n);
                assert (ticks_left <= (fast ? 79 : 159));
                assert (audio == (age < half_period));
                if (audio) assert (half_left == half_period - age);
                assert (event_ends == (age == (fast ? 79 : 159)));
            end
        end
    end
end
