# Digilent Arty A7-35 / A7-100 master XDCs, board revisions D and E.
set_property -dict {PACKAGE_PIN E3  IOSTANDARD LVCMOS33} [get_ports clk100]
create_clock -name clk100 -period 10.000 [get_ports clk100]
set_property -dict {PACKAGE_PIN D9  IOSTANDARD LVCMOS33} [get_ports {btn[0]}]
set_property -dict {PACKAGE_PIN C9  IOSTANDARD LVCMOS33} [get_ports {btn[1]}]
set_property -dict {PACKAGE_PIN B9  IOSTANDARD LVCMOS33} [get_ports {btn[2]}]
set_property -dict {PACKAGE_PIN B8  IOSTANDARD LVCMOS33} [get_ports {btn[3]}]
set_property -dict {PACKAGE_PIN A8  IOSTANDARD LVCMOS33} [get_ports {sw[0]}]
set_property -dict {PACKAGE_PIN C11 IOSTANDARD LVCMOS33} [get_ports {sw[1]}]
set_property -dict {PACKAGE_PIN C10 IOSTANDARD LVCMOS33} [get_ports {sw[2]}]
set_property -dict {PACKAGE_PIN A10 IOSTANDARD LVCMOS33} [get_ports {sw[3]}]
# JA physical contact 7 (ja[4] in Digilent's XDC) drives the MuseLab speaker.
set_property -dict {PACKAGE_PIN D13 IOSTANDARD LVCMOS33} [get_ports ja7_audio]

# Pmod bus bit order is physical contacts 1, 2, 3, 4, 7, 8, 9, 10.
set_property -dict {PACKAGE_PIN E15 IOSTANDARD LVCMOS33 PULLDOWN TRUE} [get_ports {jb[0]}]
set_property -dict {PACKAGE_PIN E16 IOSTANDARD LVCMOS33 PULLDOWN TRUE} [get_ports {jb[1]}]
set_property -dict {PACKAGE_PIN D15 IOSTANDARD LVCMOS33 PULLDOWN TRUE} [get_ports {jb[2]}]
set_property -dict {PACKAGE_PIN C15 IOSTANDARD LVCMOS33 PULLDOWN TRUE} [get_ports {jb[3]}]
set_property -dict {PACKAGE_PIN J17 IOSTANDARD LVCMOS33 PULLDOWN TRUE} [get_ports {jb[4]}]
set_property -dict {PACKAGE_PIN J18 IOSTANDARD LVCMOS33 PULLDOWN TRUE} [get_ports {jb[5]}]
set_property -dict {PACKAGE_PIN K15 IOSTANDARD LVCMOS33 PULLDOWN TRUE} [get_ports {jb[6]}]
set_property -dict {PACKAGE_PIN J15 IOSTANDARD LVCMOS33 PULLDOWN TRUE} [get_ports {jb[7]}]

set_property -dict {PACKAGE_PIN U12 IOSTANDARD LVCMOS33} [get_ports {jc[0]}]
set_property -dict {PACKAGE_PIN V12 IOSTANDARD LVCMOS33} [get_ports {jc[1]}]
set_property -dict {PACKAGE_PIN V10 IOSTANDARD LVCMOS33} [get_ports {jc[2]}]
set_property -dict {PACKAGE_PIN V11 IOSTANDARD LVCMOS33} [get_ports {jc[3]}]
set_property -dict {PACKAGE_PIN U14 IOSTANDARD LVCMOS33} [get_ports {jc[4]}]
set_property -dict {PACKAGE_PIN V14 IOSTANDARD LVCMOS33} [get_ports {jc[5]}]
set_property -dict {PACKAGE_PIN T13 IOSTANDARD LVCMOS33} [get_ports {jc[6]}]
set_property -dict {PACKAGE_PIN U13 IOSTANDARD LVCMOS33} [get_ports {jc[7]}]

# TT QSPI Pmod on JD. Pull up MISO so an absent module reads as erased flash.
set_property -dict {PACKAGE_PIN D4 IOSTANDARD LVCMOS33} [get_ports {jd[0]}]
set_property -dict {PACKAGE_PIN D3 IOSTANDARD LVCMOS33} [get_ports {jd[1]}]
set_property -dict {PACKAGE_PIN F4 IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {jd[2]}]
set_property -dict {PACKAGE_PIN F3 IOSTANDARD LVCMOS33} [get_ports {jd[3]}]
set_property -dict {PACKAGE_PIN E2 IOSTANDARD LVCMOS33} [get_ports {jd[4]}]
set_property -dict {PACKAGE_PIN D2 IOSTANDARD LVCMOS33} [get_ports {jd[5]}]
set_property -dict {PACKAGE_PIN H2 IOSTANDARD LVCMOS33} [get_ports {jd[6]}]
set_property -dict {PACKAGE_PIN G2 IOSTANDARD LVCMOS33} [get_ports {jd[7]}]

# Each input below feeds only the first stage of its synchronizer.
set_false_path -from [get_ports {btn[*] sw[*] jb[*] jd[2]}]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
