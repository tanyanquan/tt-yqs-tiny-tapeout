# From a Vivado-enabled shell in the repository root:
# vivado -mode batch -source fpga/build.tcl -tclargs 35T
# vivado -mode batch -source fpga/build.tcl -tclargs 100T
# vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab onboard
# vivado -mode batch -source fpga/build.tcl -tclargs 100T muselab aquarium
set aquarium [expr {[lindex $argv 2] eq "aquarium"}]
set onboard [expr {[lindex $argv 2] eq "onboard"}]
if {$argc < 1 || ($argc >= 3 && !$onboard && !$aquarium)} {
    error "Usage: build.tcl 35T|100T ?dip|muselab? ?onboard ?scores ...?? or build.tcl 100T muselab aquarium"
}
set variant [string toupper [lindex $argv 0]]
switch -- $variant {
    35T  { set part xc7a35ticsg324-1L }
    100T { set part xc7a100tcsg324-1 }
    default { error "Expected Arty A7 variant 35T or 100T." }
}
set here [file dirname [file normalize [info script]]]
set out [file normalize [file join build arty-flash-$variant]]
set use_dip 0
set muselab 0
if {$argc >= 2} {
    set profile [lindex $argv 1]
    switch -- $profile {
        dip { }
        muselab { set muselab 1 }
        default { error "Expected dip or muselab for the external Pmods." }
    }
    set use_dip 1
    append out -$profile
}
if {$aquarium} {
    if {$variant ne "100T" || !$muselab || $argc != 3} {
        error "The bitstream-only aquarium build requires exactly: 100T muselab aquarium"
    }
    append out -st7735
} elseif {$onboard} {
    if {$variant ne "100T"} {
        error "Onboard flash is supported on the Arty A7-100T."
    }
    append out -onboard
}
file mkdir $out
set bitfile [file join $out arty-$variant.bit]
if {$onboard} {
    set payload [file join $out songs.bin]
    set image [file join $out arty-$variant.mcs]
    # Windows may resolve python3 to a Microsoft Store alias instead of Python.
    set python {}
    foreach interpreter {python python3} {
        set candidate [auto_execok $interpreter]
        if {$candidate ne "" && ![catch {exec {*}$candidate -c {import sys; sys.exit(sys.version_info.major != 3)}}]} {
            set python $candidate
            break
        }
    }
    if {$python eq ""} { error "Install Python 3 to pack the onboard library." }
    puts [exec {*}$python [file join $here ../score/pack.py] --onboard -o $payload {*}[lrange $argv 3 end]]
}
create_project -in_memory -part $part
read_verilog [list [file join $here ../src/steve_rom.v] [file join $here ../src/flash_player.v] [file join $here arty_top.v]]
read_xdc [file join $here arty_a7.xdc]
if {$onboard || $aquarium} {
    set synth_options [list -verilog_define ARTY_ONBOARD_FLASH]
    read_xdc [file join $here onboard.xdc]
    if {$aquarium} {
        lappend synth_options -verilog_define ARTY_AQUARIUM
        read_verilog [file join $here ../src/aquarium.v]
        read_xdc [file join $here aquarium.xdc]
    }
} else {
    set synth_options {}
    read_xdc [file join $here jd.xdc]
}
synth_design {*}$synth_options -top arty_top -part $part -generic USE_DIP_PMOD=$use_dip -generic MUSELAB_PMODS=$muselab
opt_design
place_design
route_design
report_drc -file [file join $out drc.rpt]
if {$aquarium} { report_io -file [file join $out io.rpt] }
report_utilization -file [file join $out utilization.rpt]
report_timing_summary -file [file join $out timing.rpt]
foreach delay_type {max min} {
    set path [get_timing_paths -delay_type $delay_type -max_paths 1]
    if {![llength $path] || [get_property SLACK $path] < 0} {
        error "See $out/timing.rpt for the failing $delay_type timing check."
    }
}
write_bitstream -force $bitfile
if {$onboard} {
    if {[file size $bitfile] > 0x400000 || [file size $payload] != 0xc00000} {
        error "Expected up to 4 MiB of configuration and exactly 12 MiB of songs."
    }
    write_cfgmem -force -format mcs -size 16 -interface SPIx1 \
        -loadbit [list up 0x000000 $bitfile] -loaddata [list up 0x400000 $payload] $image
    puts [exec {*}$python [file join $here verify_mcs.py] $out {*}[lrange $argv 3 end]]
    puts "Verified combined flash image: $image"
}
