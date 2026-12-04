// First rising edge in reset. All subsequent pins, including reset, are free.
initial assume (!rst_n);
always @(posedge clk) begin
    assert (uio_oe == (ena ? 8'hfb : 8'h00));
    assert (uio_out[7:4] == 4'hf);
    assert (uio_out[2] == 0);
    if (!rst_n) assert (uio_out[0]);
    if (!$initstate && !$past(rst_n)) begin
        assert (uo_out == 0 && uio_out == 8'hf1);
        assert (start_sync);
    end
    if (!$initstate && $past(rst_n)) assert (start_sync == $past(start_meta));
    if (!$initstate) assert (start_meta == $past(ui_in[0]));
end
