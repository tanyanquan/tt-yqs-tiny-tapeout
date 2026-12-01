# SPDX-License-Identifier: Apache-2.0
"""Black-box pin tests for the eight-bar vocal score."""

import os
from pathlib import Path
import re
import wave

import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, Timer, ValueChange
from cocotb.utils import get_sim_time


CLOCK_HZ = 1_000_000
SAMPLE_HZ = 48_000
PS_PER_US = 1_000_000
PS_PER_S = 1_000_000_000_000
PIN_TOL_PS = 200_000   # Allow gate delay; a whole clock of error must fail.
SCORE_PATH = Path(__file__).resolve().parents[1] / "score" / "lead.txt"


def read_score():
    """Read the musical score and derive ideal frequencies independently of the ROM."""
    events = []
    semitones = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    for line in SCORE_PATH.read_text(encoding="utf-8").splitlines():
        for token in line.split():
            if token.startswith("#"):
                break
            note, ticks_text = token.split(":")
            ticks = int(ticks_text)
            assert ticks > 0, token
            hz = None
            if note != "R":
                match = re.fullmatch(r"([A-G])([#b]?)(-?\d+)", note)
                assert match, f"Invalid note {note}"
                letter, accidental, octave = match.groups()
                midi = 12 * (int(octave) + 1) + semitones[letter] + {"#": 1, "b": -1, "": 0}[accidental]
                hz = 440 * 2 ** ((midi - 69) / 12)
            events.append((note, hz, ticks))
    assert sum(ticks for _, _, ticks in events) == 8 * 16, "Expected eight bars of 4/4"
    assert any(hz is not None for _, hz, _ in events), "Score has no sounding notes"
    return events


def event_windows(events, double_speed):
    tick_us = 62_500 if double_speed else 125_000
    start_us = 0
    for note, hz, ticks in events:
        end_us = start_us + ticks * tick_us
        yield note, hz, start_us, end_us
        start_us = end_us


def first_note(windows):
    """Return its onset and half period in 1 MHz clock cycles."""
    _, frequency, start_us, _ = next(row for row in windows if row[1] is not None)
    return start_us, round(CLOCK_HZ / (2 * frequency))


def expected_edges(windows):
    previous = 0
    for _, hz, start_us, end_us in windows:
        level = int(hz is not None)
        if level != previous:
            yield start_us * PS_PER_US, level
        if hz is not None:
            half_us = round(CLOCK_HZ / (2 * hz))
            for time_us in range(start_us + half_us, end_us, half_us):
                level ^= 1
                yield time_us * PS_PER_US, level
        previous = level
    if previous:
        yield end_us * PS_PER_US, 0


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


def compare_edges(edges, expected):
    expected = list(expected)
    assert len(edges) == len(expected), f"Got {len(edges)} pin edges, expected {len(expected)}"
    for (time_ps, level), (expected_ps, expected_level) in zip(edges, expected):
        assert level == expected_level and abs(time_ps - expected_ps) <= PIN_TOL_PS, (
            f"Pin edge at {time_ps} ps -> {level}; expected {expected_ps} ps -> {expected_level}"
        )


def check_score(dut, edges, windows):
    compare_edges(edges, expected_edges(windows))

    for note, hz, start_us, end_us in windows:
        if hz is None:
            # The full edge comparison checks the level at entry and every instant of rest.
            continue
        rises = [t for t, level in edges if level and
                 start_us * PS_PER_US + PIN_TOL_PS < t < end_us * PS_PER_US - PIN_TOL_PS]
        assert len(rises) >= 2, f"Too few rising edges to measure {note}"
        measured = (len(rises) - 1) * PS_PER_S / (rises[-1] - rises[0])
        divider_hz = CLOCK_HZ / (2 * round(CLOCK_HZ / (2 * hz)))
        assert abs(measured - divider_hz) < 0.001 * divider_hz
        dut._log.info("%s at %d us: %.3f Hz over %d us", note, start_us, measured, end_us - start_us)


def write_pin_wav(edges, duration_us):
    """Sample the captured pin levels at 48 kHz with zero-order hold."""
    output = Path(os.environ.get("WAV_PATH", "output/eight-bars.wav"))
    output.parent.mkdir(parents=True, exist_ok=True)
    pcm = bytearray()
    next_edge = 0
    level = 0
    for sample in range(duration_us * SAMPLE_HZ // 1_000_000):
        sample_ps = sample * PS_PER_S // SAMPLE_HZ
        while next_edge < len(edges) and edges[next_edge][0] <= sample_ps:
            level = edges[next_edge][1]
            next_edge += 1
        pcm.append(128 + 64 * level)
    with wave.open(str(output), "wb") as stream:
        stream.setparams((1, 1, SAMPLE_HZ, 0, "NONE", "not compressed"))
        stream.writeframes(pcm)
    return output


async def assert_quiet(dut, duration_us):
    assert int(dut.uo_out.value) == 0
    edges = []
    capture = cocotb.start_soon(record_pin(dut, edges))
    await Timer(duration_us, unit="us")
    capture.cancel()
    assert not edges, "Unexpected audio edge in idle"


async def check_replay_and_reset(dut, double_speed, end_ps, windows):
    pickup_us, half_us = first_note(windows)
    edges = []
    capture = cocotb.start_soon(record_pin(dut, edges))
    onset_ps = await press(dut, double_speed)
    assert onset_ps == end_ps + PS_PER_US   # First clock after the last busy clock.
    await Timer(pickup_us + 2 * half_us, unit="us")
    await Timer(250, unit="ns")
    capture.cancel()
    compare_edges(
        [(time - onset_ps, level) for time, level in edges],
        [((pickup_us + n * half_us) * PS_PER_US, level) for n, level in enumerate((1, 0, 1))],
    )
    assert int(dut.uo_out.value) == 0x80
    await FallingEdge(dut.clk)
    dut.rst_n.value = 0
    await RisingEdge(dut.clk)
    await Timer(250, unit="ns")
    assert int(dut.uo_out.value) == 0
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    await assert_quiet(dut, pickup_us + 2 * half_us + 5)


@cocotb.test()
@cocotb.parametrize(double_speed=[0, 1])
async def play_score(dut, double_speed):
    windows = list(event_windows(read_score(), double_speed))
    duration_us = windows[-1][3]
    await reset(dut)
    edges = []
    capture = cocotb.start_soon(record_pin(dut, edges))
    onset_ps = await press(dut, double_speed)
    await FallingEdge(dut.clk)
    dut.ui_in.value = ((1 - double_speed) << 1) | 1   # Change speed during playback.
    await Timer(duration_us - 1, unit="us")
    dut.ui_in.value = (1 - double_speed) << 1         # Release for the last busy clock.
    await RisingEdge(dut.clk)
    end_ps = get_sim_time(unit="ps")
    assert end_ps == onset_ps + duration_us * PS_PER_US
    await Timer(250, unit="ns")
    capture.cancel()
    assert int(dut.uo_out.value) == 0
    assert int(dut.uio_out.value) == int(dut.uio_oe.value) == 0
    relative = [(time - onset_ps, level) for time, level in edges]
    check_score(dut, relative, windows)
    if not double_speed:
        path = write_pin_wav(relative, duration_us)
        dut._log.info("Wrote normal-speed uo_out[7] capture to %s", path)
    await check_replay_and_reset(dut, double_speed, end_ps, windows)


@cocotb.test()
@cocotb.parametrize(double_speed=[0, 1])
async def reject_start_on_last_clock(dut, double_speed):
    windows = list(event_windows(read_score(), double_speed))
    pickup_us, half_us = first_note(windows)
    await reset(dut)
    await press(dut, double_speed)
    await FallingEdge(dut.clk)
    dut.ui_in.value = double_speed << 1
    await Timer(windows[-1][3] - 1, unit="us")
    dut.ui_in.value = (double_speed << 1) | 1
    await RisingEdge(dut.clk)           # Last busy clock.
    await Timer(250, unit="ns")
    await assert_quiet(dut, pickup_us + 2 * half_us + 5)


@cocotb.test()
async def held_cue_plays_once(dut):
    windows = list(event_windows(read_score(), double_speed=1))
    pickup_us, half_us = first_note(windows)
    await reset(dut)
    await press(dut, double_speed=1)
    await Timer(windows[-1][3], unit="us")
    await Timer(250, unit="ns")
    await assert_quiet(dut, pickup_us + 2 * half_us + 5)
