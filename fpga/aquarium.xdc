# TFT on JD1, JD2, JD4 and JD9 (jd[0], jd[1], jd[3], jd[6]).
# The other JD contacts are unused. Do not load the QSPI Pmod constraints.
set_property -dict {PACKAGE_PIN D4 IOSTANDARD LVCMOS33} [get_ports tft_cs_n]
set_property -dict {PACKAGE_PIN D3 IOSTANDARD LVCMOS33} [get_ports tft_mosi]
set_property -dict {PACKAGE_PIN F3 IOSTANDARD LVCMOS33} [get_ports tft_sck]
set_property -dict {PACKAGE_PIN H2 IOSTANDARD LVCMOS33} [get_ports tft_dc]
