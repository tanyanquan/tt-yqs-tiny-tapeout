// First rising edge in reset. All subsequent pins, including reset, are free.
initial assume (!rst_n);
always @(posedge clk) begin
    assert (uio_oe == (ena ? 8'hfb : 8'h00));
    assert (uio_out[6:4] == 3'b111);
    if (!$initstate) begin
        if (stacked_audio) begin
            assert (aquarium_mode && uio_out[7] == audio);
            assert (uo_out[7:6] == {2{tft_rst_n}});
        end else assert (uio_out[7] && uo_out[7] == audio);
    end
    assert (uio_out[2] == 0);
    if (!rst_n) assert (uio_out[0]);
    if (!$initstate && !$past(rst_n)) begin
        assert (aquarium_mode == ($past(ui_in) == 8'ha8 || $past(ui_in) == 8'haa));
        assert (stacked_audio == ($past(ui_in) == 8'haa));
        assert (uo_out == (aquarium_mode ? 8'h01 : 8'h00) && uio_out == (stacked_audio ? 8'h71 : 8'hf1));
        assert (start_sync);
    end
    if (!$initstate && $past(rst_n)) begin
        assert (start_sync == $past(start_meta));
        assert (aquarium_mode == $past(aquarium_mode));
        assert (stacked_audio == $past(stacked_audio));
    end
    if (!$initstate) assert (start_meta == $past(ui_in[0]));
end
