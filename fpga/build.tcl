# From a Vivado-enabled shell in the repository root:
# vivado -mode batch -source fpga/build.tcl -tclargs 35T
# vivado -mode batch -source fpga/build.tcl -tclargs 100T
if {$argc != 1} {
    error "Pass the variant printed on the board (35T or 100T)."
}
set variant [string toupper [lindex $argv 0]]
switch -- $variant {
    35T  { set part xc7a35ticsg324-1L }
    100T { set part xc7a100tcsg324-1 }
    default { error "Expected Arty A7 variant 35T or 100T." }
}
set here [file dirname [file normalize [info script]]]
set out [file normalize [file join build arty-$variant]]
file mkdir $out
create_project -in_memory -part $part
read_verilog [list [file join $here ../src/melody_score.v] \
                   [file join $here ../src/melody_core.v] \
                   [file join $here arty_top.v]]
read_xdc [file join $here arty_a7.xdc]
synth_design -top arty_top -part $part
opt_design
place_design
route_design
report_utilization -file [file join $out utilization.rpt]
report_timing_summary -file [file join $out timing.rpt]
foreach delay_type {max min} {
    set path [get_timing_paths -delay_type $delay_type -max_paths 1]
    if {![llength $path] || [get_property SLACK $path] < 0} {
        error "See $out/timing.rpt for the failing $delay_type timing check."
    }
}
write_bitstream -force [file join $out arty-$variant.bit]
