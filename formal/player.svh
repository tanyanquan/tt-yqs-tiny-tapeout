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
            assert (state == IDLE && select_n && !active_event);
            assert (!sclk && !audio && segments == 0);
        end
        if ($past(rst_n && take_record && active_event && next_units == 0)) begin
            assert (!previous_start && state == IDLE);
            assert (cue == start);
        end else begin
            assert (previous_start == (!$past(rst_n) || $past(start)));
        end
        if ($past(rst_n)) begin
            // A low S1 clears the final built-in rest on this enable,
            // whether released before the rest or partway through it.
            if ($past(active_event && select_n && !sounding && !start && steve_record == 0))
                assert (state == IDLE && !active_event && !previous_start);
            if ($past(active_event && !(step && ticks_left == 0 && units_left == 1) &&
                      (!select_n || sounding || start || steve_record != 0)))
                assert (active_event && segments == $past(segments));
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
            if ($past(active_event && !event_ends)) begin
                assert (active_event && segments == $past(segments));
                assert (pwm == $past(pwm) && half_period == $past(half_period));
                if (pwm) assert (age == $past(age) + 1);
            end
            if ($past(take_record && !select_n && shift[24] && shift[15:0] == 1)) begin
                assert (active_event && pwm && age == 0);
                assert (segments == $past(shift[31:25]));
                assert (half_period == $past(shift[23:16]));
            end
            if ($past(take_record && !select_n && shift[31:24] == 8'h20 &&
                      shift[23:16] <= 160 && shift[15:0] == 1)) begin
                assert (active_event && pwm && age == 0 && segments == 7'h77);
                assert (half_period == $past(shift[23:16]));
            end
            if ($past(take_record && (next_units == 0 || next_units == 16'hffff)))
                assert (state == IDLE);
        end
        if (state == IDLE) assert (select_n && !active_event);
        if (select_n) assert (cs_n && !sclk && !shifting && !pwm);
        if (!shifting) assert (!sclk && bit_index == 31);
        if (active_event) begin
            assert (state == READY || state == RECEIVE);
            assert (units_left != 0);
            // Only a silent ROM event can precede the built-in terminator.
            if (select_n) begin
                assert (steve_index <= 38);
                if (steve_index == 38) assert (!sounding);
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
