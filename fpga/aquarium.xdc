# Bench test for MuseLab LCD on JD with reset on both JD9 and JD10.
set_property -dict {PACKAGE_PIN D4 IOSTANDARD LVCMOS33} [get_ports tft_cs_n]
set_property -dict {PACKAGE_PIN D3 IOSTANDARD LVCMOS33} [get_ports tft_mosi]
set_property -dict {PACKAGE_PIN F4 IOSTANDARD LVCMOS33} [get_ports tft_dc]
set_property -dict {PACKAGE_PIN F3 IOSTANDARD LVCMOS33} [get_ports tft_sck]
set_property -dict {PACKAGE_PIN H2 IOSTANDARD LVCMOS33} [get_ports tft_rst_n]
set_property -dict {PACKAGE_PIN G2 IOSTANDARD LVCMOS33} [get_ports tft_rst_alt_n]
