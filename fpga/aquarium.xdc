# ST7735 via individual jumper wires only. Do not plug the module directly into JD.
# JD1 CS, JD2 MOSI, JD3 D/C, JD4 SCK, JD9 active-low RESET.
set_property -dict {PACKAGE_PIN D4 IOSTANDARD LVCMOS33} [get_ports tft_cs_n]
set_property -dict {PACKAGE_PIN D3 IOSTANDARD LVCMOS33} [get_ports tft_mosi]
set_property -dict {PACKAGE_PIN F4 IOSTANDARD LVCMOS33} [get_ports tft_dc]
set_property -dict {PACKAGE_PIN F3 IOSTANDARD LVCMOS33} [get_ports tft_sck]
set_property -dict {PACKAGE_PIN H2 IOSTANDARD LVCMOS33} [get_ports tft_rst_n]
