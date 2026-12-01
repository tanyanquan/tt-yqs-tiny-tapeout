# SPDX-License-Identifier: Apache-2.0
"""Black-box tests of the bring-up score at the Tiny Tapeout pins."""

import os
from pathlib import Path
import wave

import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, Timer, ValueChange
from cocotb.utils import get_sim_time


PS_PER_US = 1_000_000
PS_PER_S = 1_000_000_000_000
CLOCK_HZ = 1_000_000
SAMPLE_HZ = 48_000
# The pin may have cell/route delay in the gate-level simulation. A full
# clock of error must still fail; compare the RTL and GL to the same score.
PIN_TOL_PS = 200_000
SCORE_HZ = (440.0, None, 440.0, 440.0 * 2 ** (7 / 12))


async def reset(dut):
    dut.ena.value = 1
    dut.uio_in.value = 0xFF
    dut.ui_in.value = 0
    dut.rst_n.value = 0
    await Timer(4, unit="us")
    await FallingEdge(dut.clk)
    assert int(dut.uo_out.value) == 0
    assert int(dut.uio_out.value) == int(dut.uio_oe.value) == 0
    dut.rst_n.value = 1


async def press(dut, double_speed):
    await FallingEdge(dut.clk)
    dut.ui_in.value = (double_speed << 1) | 1
    await RisingEdge(dut.clk)
    return get_sim_time(unit="ps")


async def record_pin(dut, edges):
    while True:
        await ValueChange(dut.uo_out)
        value = int(dut.uo_out.value)
        assert value in (0x00, 0x80), f"Unexpected output pins: {value:#04x}"
        edges.append((get_sim_time(unit="ps"), value >> 7))


def expected_edges(quarter_us):
    """An independent oracle from equal-tempered pitches and quarter lengths."""
    previous = 0
    for index, hz in enumerate(SCORE_HZ):
        onset = index * quarter_us
        level = int(hz is not None)
        if level != previous:
            yield onset * PS_PER_US, level
        if hz is not None:
            half_us = round(CLOCK_HZ / (2 * hz))
            for offset in range(half_us, quarter_us, half_us):
                level ^= 1
                yield (onset + offset) * PS_PER_US, level
        previous = level
    if previous:
        yield len(SCORE_HZ) * quarter_us * PS_PER_US, 0


def check_score(dut, edges, quarter_us):
    expected = list(expected_edges(quarter_us))
    assert len(edges) == len(expected), f"Got {len(edges)} pin edges, expected {len(expected)}"
    for (time_ps, level), (expected_ps, expected_level) in zip(edges, expected):
        assert level == expected_level and abs(time_ps - expected_ps) <= PIN_TOL_PS, (
            f"Pin edge at {time_ps} ps -> {level}; expected {expected_ps} ps -> {expected_level}"
        )

    for index, hz in enumerate(SCORE_HZ):
        begin = index * quarter_us * PS_PER_US
        end = begin + quarter_us * PS_PER_US
        interior = [t for t, level in edges if level and begin + PIN_TOL_PS < t < end - PIN_TOL_PS]
        if hz is None:
            assert not interior
            dut._log.info("Event %d: rest, %d us", index + 1, quarter_us)
        else:
            assert len(interior) >= 2
            measured = (len(interior) - 1) * PS_PER_S / (interior[-1] - interior[0])
            assert abs(measured - hz) < 0.001 * hz
            dut._log.info("Event %d: %.3f Hz from rising pin edges, %d us", index + 1, measured, quarter_us)


def write_pin_wav(edges, duration_us):
    """Zero-order hold of the captured pin, sampled at 48 kHz."""
    output = Path(os.environ.get("WAV_PATH", "output/bringup.wav"))
    output.parent.mkdir(parents=True, exist_ok=True)
    pcm = bytearray()
    next_edge = 0
    level = 0  # observed idle level immediately before cue
    for sample in range(duration_us * SAMPLE_HZ // 1_000_000):
        sample_ps = sample * PS_PER_S // SAMPLE_HZ
        while next_edge < len(edges) and edges[next_edge][0] <= sample_ps:
            level = edges[next_edge][1]
            next_edge += 1
        # Unsigned 8-bit PCM: low is silence, high is +64.
        pcm.append(128 + 64 * level)
    with wave.open(str(output), "wb") as stream:
        stream.setparams((1, 1, SAMPLE_HZ, 0, "NONE", "not compressed"))
        stream.writeframes(pcm)
    return output


@cocotb.test()
@cocotb.parametrize(double_speed=[0, 1])
async def play_score(dut, double_speed):
    await reset(dut)
    edges = []
    capture = cocotb.start_soon(record_pin(dut, edges))
    onset = await press(dut, double_speed)
    quarter_us = 250_000 if double_speed else 500_000
    duration_us = len(SCORE_HZ) * quarter_us
    await Timer(100, unit="us")
    # Keep start high beyond the end. Move the speed switch during A4.
    dut.ui_in.value = ((1 - double_speed) << 1) | 1
    await Timer(duration_us - 100 + 10_000, unit="us")
    capture.cancel()
    assert int(dut.uo_out.value) == 0
    assert int(dut.uio_out.value) == int(dut.uio_oe.value) == 0
    relative = [(time - onset, level) for time, level in edges]
    check_score(dut, relative, quarter_us)
    if not double_speed:
        path = write_pin_wav(relative, duration_us)
        dut._log.info("Wrote normal-speed uo_out[7] capture to %s", path)

    # A second physical press restarts from A4. Abort it while the pin is
    # high, then keep start held across reset release and check for silence.
    await FallingEdge(dut.clk)
    dut.ui_in.value = 0
    await press(dut, double_speed)
    await Timer(250, unit="ns")
    assert int(dut.uo_out.value) == 0x80
    for expected in (0, 0x80):
        await Timer(1136, unit="us")
        assert int(dut.uo_out.value) == expected, "Replay did not begin with A4"
    await FallingEdge(dut.clk)
    dut.rst_n.value = 0
    await RisingEdge(dut.clk)
    await Timer(250, unit="ns")
    assert int(dut.uo_out.value) == 0
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    mute_edges = []
    mute = cocotb.start_soon(record_pin(dut, mute_edges))
    await Timer(5000, unit="us")
    mute.cancel()
    assert not mute_edges, "Reset release retriggered a held start"


@cocotb.test()
@cocotb.parametrize(double_speed=[0, 1])
async def exact_end_of_last_note(dut, double_speed):
    # E5 ends in a low half-cycle. There is no pin edge at the exact end.
    # Probe the boundary with two fresh runs, testing the last busy clock
    # and the first clock that can accept the next start.
    duration_us = 1_000_000 if double_speed else 2_000_000
    for clocks_past_end, expected in ((0, 0), (1, 0x80)):
        await reset(dut)
        await press(dut, double_speed)
        await FallingEdge(dut.clk)
        dut.ui_in.value = double_speed << 1
        await Timer(duration_us + clocks_past_end - 1, unit="us")
        dut.ui_in.value = (double_speed << 1) | 1
        await RisingEdge(dut.clk)
        await Timer(250, unit="ns")
        assert int(dut.uo_out.value) == expected, (
            f"Unexpected response to start at {duration_us + clocks_past_end} us"
        )
