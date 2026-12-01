# SPDX-License-Identifier: Apache-2.0
"""Black-box pin tests for the eight-bar vocal score."""

import os
from pathlib import Path
import re
import wave

import cocotb
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge, Timer, ValueChange
from cocotb.utils import get_sim_time


CLOCK_HZ = 1_000_000
CUE_SYNC_CYCLES = 2
SAMPLE_HZ = 48_000
PS_PER_US = 1_000_000
PS_PER_S = 1_000_000_000_000
PIN_TOL_PS = 200_000   # Allow gate delay; a whole clock of error must fail.
SCORE_PATH = Path(__file__).resolve().parents[1] / "score" / "lead.txt"


NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
SEGMENTS = {"A": 0x77, "B": 0x7C, "C": 0x39, "D": 0x5E,
            "E": 0x79, "F": 0x71, "G": 0x3D, "R": 0}
MAGNITUDE_SEGMENTS = (0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D,
                      0x07, 0x7F, 0x6F, 0x77, 0x7C, 0x39)


def read_score(transpose=0):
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
            tied = note.startswith("~")
            if tied:
                note = note[1:]
            hz = None
            if note != "R":
                match = re.fullmatch(r"([A-G])([#b]?)(-?\d+)", note)
                assert match, f"Invalid note {note}"
                letter, accidental, octave = match.groups()
                midi = 12 * (int(octave) + 1) + semitones[letter] + {"#": 1, "b": -1, "": 0}[accidental]
                midi += transpose
                hz = 440 * 2 ** ((midi - 69) / 12)
                note = f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"
            if tied:
                assert hz is not None and events and events[-1][0] == note, f"Invalid tie {token}"
                ticks += events.pop()[2]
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


def pitch_switches(semitones):
    return (int(semitones < 0) << 6) | (abs(semitones) << 2)


async def set_and_check_view(dut, controls, expected):
    await FallingEdge(dut.clk)
    dut.ui_in.value = controls
    await RisingEdge(dut.clk)
    await Timer(250, unit="ns")
    assert int(dut.uo_out.value) & 0x7F == expected, f"ui_in={controls:#04x}"


async def press(dut, double_speed, transpose=0):
    await FallingEdge(dut.clk)
    dut.ui_in.value = pitch_switches(transpose) | (double_speed << 1) | 1
    await ClockCycles(dut.clk, 1 + CUE_SYNC_CYCLES)
    return get_sim_time(unit="ps")


async def record_pin(dut, edges):
    while True:
        await ValueChange(dut.audio_pin)
        edges.append((get_sim_time(unit="ps"), int(dut.audio_pin.value)))


async def check_display(dut, onset_ps, windows):
    for note, _, start_us, end_us in windows:
        for sample_us in (start_us, (start_us + end_us) // 2, end_us - 1):
            # Read the settled glyph a quarter clock after the sample edge.
            sample_ps = onset_ps + sample_us * PS_PER_US + 250_000
            await Timer(sample_ps - get_sim_time(unit="ps"), unit="ps")
            segments = int(dut.uo_out.value) & 0x7F
            assert segments == SEGMENTS[note[0]], f"{note} at {sample_us} us: segments {segments:#04x}"


def compare_edges(edges, expected):
    expected = list(expected)
    assert len(edges) == len(expected), f"Got {len(edges)} pin edges, expected {len(expected)}"
    for (time_ps, level), (expected_ps, expected_level) in zip(edges, expected):
        assert level == expected_level and abs(time_ps - expected_ps) <= PIN_TOL_PS, (
            f"Pin edge at {time_ps} ps -> {level}; expected {expected_ps} ps -> {expected_level}"
        )


def check_d4_tie(dut, edges, double_speed):
    # The supplied score starts D4 on tick 62, crosses bar five on tick 64,
    # and plays C4 on tick 78. Check the physical edges without reading the ROM
    # or score file: even if both accidentally lose the tie, this check fails.
    tick_us = 62_500 if double_speed else 125_000
    onset_us = 62 * tick_us
    barline_ps = 64 * tick_us * PS_PER_US
    half_us = 1703  # D4 at the 1 MHz demo clock.
    periods = (2 * tick_us) // half_us
    before = next(edge for edge in reversed(edges) if edge[0] < barline_ps)
    after = next(edge for edge in edges if edge[0] >= barline_ps)
    expected = [((onset_us + n * half_us) * PS_PER_US, 1 - n % 2) for n in (periods, periods + 1)]
    compare_edges([before, after], expected)
    dut._log.info("D4 pin edges around bar five: %.3f us -> %d, %.3f us -> %d",
                  before[0] / PS_PER_US, before[1], after[0] / PS_PER_US, after[1])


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


def write_pin_wav(edges, duration_us, path_env="WAV_PATH", filename="eight-bars.wav"):
    """Sample the captured pin levels at 48 kHz with zero-order hold."""
    output = Path(os.environ.get(path_env, Path("output") / filename))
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


async def check_replay_and_reset(dut, end_ps, windows):
    pickup_us, half_us = first_note(windows)
    edges = []
    capture = cocotb.start_soon(record_pin(dut, edges))
    # The synchronized second cue arrives on the first idle edge.
    await RisingEdge(dut.clk)
    onset_ps = get_sim_time(unit="ps")
    assert onset_ps == end_ps + PS_PER_US   # First clock after the last busy clock.
    await Timer(pickup_us + 2 * half_us, unit="us")
    await Timer(250, unit="ns")
    capture.cancel()
    compare_edges(
        [(time - onset_ps, level) for time, level in edges],
        [((pickup_us + n * half_us) * PS_PER_US, level) for n, level in enumerate((1, 0, 1))],
    )
    assert int(dut.audio_pin.value) == 1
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
    display = cocotb.start_soon(check_display(dut, onset_ps, windows))
    await FallingEdge(dut.clk)
    dut.ui_in.value = ((1 - double_speed) << 1) | 1   # Change speed during playback.
    # Send the raw release/replay two edges ahead of the intended core edges.
    await Timer(duration_us - 1 - CUE_SYNC_CYCLES, unit="us")
    dut.ui_in.value = (1 - double_speed) << 1
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.ui_in.value = (double_speed << 1) | 1
    await ClockCycles(dut.clk, CUE_SYNC_CYCLES)
    end_ps = get_sim_time(unit="ps")
    assert end_ps == onset_ps + duration_us * PS_PER_US
    await Timer(250, unit="ns")
    capture.cancel()
    await display
    assert int(dut.uo_out.value) == 0
    assert int(dut.uio_out.value) == int(dut.uio_oe.value) == 0
    relative = [(time - onset_ps, level) for time, level in edges]
    check_d4_tie(dut, relative, double_speed)
    check_score(dut, relative, windows)
    if not double_speed:
        path = write_pin_wav(relative, duration_us)
        dut._log.info("Wrote normal-speed uo_out[7] capture to %s", path)
    await check_replay_and_reset(dut, end_ps, windows)


@cocotb.test()
async def start_held_on_single_reset_clock(dut):
    await reset(dut)
    # A cue which arrives with reset must not emerge later from the pipeline.
    dut.ui_in.value = 1
    dut.rst_n.value = 0
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    await assert_quiet(dut, 5)

    # One clock sampling low rearms the cue. The third edge sampling a
    # subsequently held high starts the opening note.
    await FallingEdge(dut.clk)
    dut.ui_in.value = 0
    await FallingEdge(dut.clk)
    dut.ui_in.value = 1
    for _ in range(CUE_SYNC_CYCLES):
        await RisingEdge(dut.clk)
        await Timer(250, unit="ns")
        assert int(dut.uo_out.value) == 0
    await RisingEdge(dut.clk)
    await Timer(250, unit="ns")
    assert int(dut.uo_out.value) == (0x80 | SEGMENTS["E"])


@cocotb.test()
@cocotb.parametrize(double_speed=[0, 1])
async def reject_start_on_last_clock(dut, double_speed):
    transpose = -12 if double_speed else 7
    controls = pitch_switches(transpose) | (double_speed << 1)
    windows = list(event_windows(read_score(transpose), double_speed))
    pickup_us, half_us = first_note(windows)
    await reset(dut)
    edges = []
    capture = cocotb.start_soon(record_pin(dut, edges))
    onset_ps = await press(dut, double_speed, transpose)
    display = cocotb.start_soon(check_display(dut, onset_ps, windows))
    await FallingEdge(dut.clk)
    dut.ui_in.value = controls
    await Timer(windows[-1][3] - 1 - CUE_SYNC_CYCLES, unit="us")
    dut.ui_in.value = controls | 1
    await ClockCycles(dut.clk, 1 + CUE_SYNC_CYCLES)  # Last busy clock.
    await Timer(250, unit="ns")
    capture.cancel()
    await display
    relative = [(time - onset_ps, level) for time, level in edges]
    check_score(dut, relative, windows)
    if not double_speed:
        path = write_pin_wav(relative, windows[-1][3], "TRANSPOSE_WAV_PATH", "eight-bars-plus-seven.wav")
        dut._log.info("Wrote +7 semitone normal-speed pin capture to %s", path)
    await assert_quiet(dut, pickup_us + 2 * half_us + 5)


@cocotb.test()
async def held_cue_plays_once(dut):
    # Flip midway through a sounding note, then again during a later rest.
    low = read_score(-12)
    fifth = read_score(7)
    high = read_score(12)
    rest_index = next(i for i in range(3, len(low)) if low[i][1] is None)
    # Change to -5 in the first half-beat of the tied D4. It is already
    # sounding at +12 (D5), and the C4 after the tie must be the first G3.
    down_five = read_score(-5)
    following_c4_us = 78 * 62_500
    c_index = next(i for i, w in enumerate(event_windows(high, 1)) if w[2] == following_c4_us)
    windows = list(event_windows(low[:2] + fifth[2:rest_index] + high[rest_index:c_index] + down_five[c_index:],
                                 double_speed=1))
    switch_us = (windows[1][2] + windows[1][3]) // 2
    rest_switch_us = (windows[rest_index][2] + windows[rest_index][3]) // 2
    pickup_us, half_us = first_note(windows)
    await reset(dut)
    edges = []
    capture = cocotb.start_soon(record_pin(dut, edges))
    onset_ps = await press(dut, double_speed=1, transpose=-12)
    display = cocotb.start_soon(check_display(dut, onset_ps, windows))
    await Timer(switch_us, unit="us")
    # Keep start high. Preview +7 immediately, then show the still-sounding note.
    await set_and_check_view(dut, 0x80 | pitch_switches(7) | 3, MAGNITUDE_SEGMENTS[7])
    await set_and_check_view(dut, pitch_switches(7) | 3, SEGMENTS[windows[1][0][0]])
    await Timer(onset_ps + rest_switch_us * PS_PER_US - get_sim_time(unit="ps"), unit="ps")
    # A rest keeps audio low as the live display changes from 7 to C to blank.
    await set_and_check_view(dut, 0x80 | pitch_switches(7) | 3, MAGNITUDE_SEGMENTS[7])
    await set_and_check_view(dut, 0x80 | pitch_switches(12) | 3, MAGNITUDE_SEGMENTS[12])
    await set_and_check_view(dut, pitch_switches(12) | 3, 0)
    await Timer(onset_ps + 63 * 62_500 * PS_PER_US - get_sim_time(unit="ps"), unit="ps")
    await set_and_check_view(dut, 0x80 | pitch_switches(-5) | 3, MAGNITUDE_SEGMENTS[5])
    await set_and_check_view(dut, pitch_switches(-5) | 3, SEGMENTS["D"])
    await Timer(onset_ps + 64 * 62_500 * PS_PER_US - get_sim_time(unit="ps"), unit="ps")
    await Timer(250, unit="ns")
    assert int(dut.uo_out.value) & 0x7F == SEGMENTS["D"], "Tied D5 must continue across bar five"
    end_ps = onset_ps + windows[-1][3] * PS_PER_US
    await Timer(end_ps - get_sim_time(unit="ps"), unit="ps")
    await Timer(250, unit="ns")
    capture.cancel()
    await display
    check_score(dut, [(time - onset_ps, level) for time, level in edges], windows)
    await assert_quiet(dut, pickup_us + 2 * half_us + 5)


@cocotb.test()
async def all_pitch_switch_settings(dut):
    for down in (0, 1):
        for magnitude in range(16):
            signed = min(magnitude, 12) * (-1 if down else 1)
            windows = list(event_windows(read_score(signed), double_speed=1))
            note, _, start_us, _ = next(w for w in windows if w[1] is not None)
            _, half_us = first_note(windows)
            await reset(dut)
            # Drive the pins directly to cover negative zero and all six clamped codes.
            switches = (down << 6) | (magnitude << 2)
            await set_and_check_view(dut, 0x80 | switches, MAGNITUDE_SEGMENTS[min(magnitude, 12)])
            assert int(dut.audio_pin.value) == 0
            await FallingEdge(dut.clk)
            dut.ui_in.value = switches | 3
            edges = []
            capture = cocotb.start_soon(record_pin(dut, edges))
            await ClockCycles(dut.clk, 1 + CUE_SYNC_CYCLES)
            onset_ps = get_sim_time(unit="ps")
            await Timer(start_us + 2 * half_us, unit="us")
            await Timer(250, unit="ns")
            capture.cancel()
            compare_edges([(time - onset_ps, level) for time, level in edges],
                          [((start_us + n * half_us) * PS_PER_US, level)
                           for n, level in enumerate((1, 0, 1))])
            assert int(dut.uo_out.value) & 0x7F == SEGMENTS[note[0]], (signed, note)
    await FallingEdge(dut.clk)
    dut.ui_in.value = 0xFF
    dut.rst_n.value = 0
    await RisingEdge(dut.clk)
    await Timer(250, unit="ns")
    assert int(dut.uo_out.value) == 0, "Reset must blank even the live magnitude display"
