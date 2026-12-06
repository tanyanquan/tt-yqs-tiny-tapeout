# SPDX-License-Identifier: Apache-2.0
"""Pin-level tests of the built-in Steve score and the external SPI song library."""

import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import cocotb
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge, Timer, ValueChange, with_timeout
from cocotb.utils import get_sim_time


SCORE_DIR = Path(__file__).resolve().parents[1] / "score"
SEGMENTS = {"A": 0x77, "B": 0x7C, "C": 0x39, "D": 0x5E,
            "E": 0x79, "F": 0x71, "G": 0x3D, "R": 0}
SLOT_SIZE = 1 << 18
STEVE_WAV = Path("output/eight-bars.wav")
FLASH_CS = 0x01
MOSI = 0x02
MISO = 0x04
SCK = 0x08
NS_PER_SECOND = 1_000_000_000
SAMPLE_RATE = 48_000
CLOCK_PS = 62_500
GATES = os.environ.get("GATES") == "yes"


class SerialNor:
    """Model a mode-0 SPI NOR's 03h read command using only bidirectional pins."""

    def __init__(self, dut, contents, miso_delay_ns=15, *, stacked=False):
        self.stacked = stacked
        self.dut = dut
        self.contents = contents  # A sparse {byte address: byte value} mapping.
        self.addresses = []
        self.miso_delay_ns = miso_delay_ns

    async def run(self):
        dut = self.dut
        previous_cs = True
        previous_clk = False
        header = bits = 0
        while True:
            await ValueChange(dut.uio_out)
            # Let gate-level output paths settle before reading the full bus.
            await Timer(15, unit="ns")
            pins = int(dut.uio_out.value)
            if self.stacked:
                pins |= 0x80  # Audio Pmod pulls downstream RAM B CS# high.
            cs = bool(pins & FLASH_CS)
            clock = bool(pins & SCK)
            if not cs:
                assert int(dut.uio_oe.value) == 0xFB, "MISO must be an input"
                assert pins & 0xF0 == 0xF0, "Both RAMs deselected, /WP and /HOLD high"
                if previous_cs:
                    assert not clock, "SPI mode 0 starts with SCK low"
                    header = bits = 0
                if clock and not previous_clk:
                    if bits < 32:
                        header = (header << 1) | int(bool(pins & MOSI))
                    bits += 1
                    if bits == 32:
                        assert header >> 24 == 0x03, f"Unexpected NOR command {header >> 24:#x}"
                        address = header & 0xFFFFFF
                        self.addresses.append(address)
                if previous_clk and not clock and bits >= 32:
                    offset, bit = divmod(bits - 32, 8)
                    byte = self.contents.get(address + offset, 0xFF)
                    # The pin-settling wait above is part of the response delay.
                    if self.miso_delay_ns > 15:
                        await Timer(self.miso_delay_ns - 15, unit="ns")
                    dut.uio_in.value = MISO if byte & (0x80 >> bit) else 0
            else:
                dut.uio_in.value = MISO  # Simulate a pull-up on the released data pin.
            previous_cs, previous_clk = cs, clock


async def reset(dut, controls=0):
    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.ui_in.value = controls
    await Timer(5, unit="us")
    await FallingEdge(dut.clk)
    assert_quiet(dut)
    dut.rst_n.value = 1
    await Timer(6, unit="us")


def assert_quiet(dut):
    assert int(dut.uo_out.value) == 0, "Expected silent output and blank digit"
    assert int(dut.uio_oe.value) == 0xFB
    pins = int(dut.uio_out.value)
    assert pins & (FLASH_CS | SCK | 0xF0) == FLASH_CS | 0xF0


async def start(dut, slot, fast=False):
    controls = (slot << 2) | (int(fast) << 1)
    dut.ui_in.value = controls
    await Timer(6, unit="us")
    await FallingEdge(dut.clk)
    dut.ui_in.value = controls | 1
    # Two synchronizer stages, then the edge that latches the cue and switches.
    await ClockCycles(dut.clk, 3)
    return int(get_sim_time(unit="ns"))


async def audio_rise(dut):
    await with_timeout(RisingEdge(dut.audio_pin), 300, "us")
    return int(get_sim_time(unit="ns"))


async def at_ns(when):
    delay = when - int(get_sim_time(unit="ns"))
    assert delay > 0, "Test exceeded the expected event boundary"
    await Timer(delay, unit="ns")


def event(letter, half_period, duration):
    assert duration >= 2, "Single-unit records use pwm_frame()"
    word = ("RABCDEFG".index(letter) << 29) | (half_period << 16) | duration
    return word.to_bytes(4, "big")


def pwm_frame(width, mask=0x77):
    return bytes([(mask << 1) | 1, width, 0, 1])


def store(memory, slot, data):
    memory.update((slot * SLOT_SIZE + i, byte) for i, byte in enumerate(data))


async def check_pitch(dut, half_period_us):
    await with_timeout(RisingEdge(dut.audio_pin), 20, "ms")
    rising = get_sim_time(unit="ns")
    await with_timeout(FallingEdge(dut.audio_pin), 10, "ms")
    measured = get_sim_time(unit="ns") - rising
    assert abs(measured - half_period_us * 1000) < 200, (half_period_us, measured)


@cocotb.test()
async def exact_boundaries_and_recue(dut):
    # Literal test vectors independent of the packer, in the top flash slot.
    memory = {}
    store(memory, 63, event("C", 100, 5) + event("R", 0, 2)
          + event("G", 83, 5) + bytes(4))
    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())

    for fast in (False, True):
        await start(dut, 63, fast)
        onset = await audio_rise(dut)
        # Toggle speed and song selection mid-note; both latch on the cue.
        dut.ui_in.value = int(not fast) << 1  # Release S1 for a single pass.
        await check_pitch(dut, 100)
        unit_ns = 80_000 if fast else 160_000
        for elapsed, letter in [(5*unit_ns-300, "C"), (5*unit_ns+300, "R"),
                                (7*unit_ns-300, "R"), (7*unit_ns+300, "G")]:
            await at_ns(onset + elapsed)
            pins = int(dut.uo_out.value)
            assert pins & 0x7F == SEGMENTS[letter]
            if letter == "R":
                assert pins == 0
        await check_pitch(dut, 83)
        await at_ns(onset + 12*unit_ns - 300)
        assert int(dut.uo_out.value) & 0x7F == SEGMENTS["G"]
        await at_ns(onset + 12*unit_ns + 300)
        assert_quiet(dut)
        # The released cue must not launch slot zero.
        await Timer(300, unit="us")
        assert_quiet(dut)
        assert flash.addresses == [63 * SLOT_SIZE] * (1 + fast)


@cocotb.test()
async def held_start_loops_and_resamples(dut):
    """Repeat a score, switch to PWM at the next cue, then release mid-pass."""
    memory = {}
    store(memory, 10, event("C", 100, 2) + bytes(4))
    store(memory, 11, pwm_frame(40) + pwm_frame(0) + bytes(4))
    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())

    await start(dut, 10)
    cue = get_sim_time(unit="ps")
    for index, slot in enumerate((10, 10, 11, 11)):
        is_pwm = slot == 11
        onset = cue + 129 * CLOCK_PS
        await with_timeout(RisingEdge(dut.audio_pin), 12, "us")
        assert abs(get_sim_time(unit="ps") - onset) < 20_000
        await Timer(25, unit="ns")
        assert int(dut.uo_out.value) == 0x80 | SEGMENTS["A" if is_pwm else "C"]
        if index == 1:
            dut.ui_in.value = (11 << 2) | 3  # Keep S1 high, select S2 and slot 11.
        if index == 3:
            dut.ui_in.value = 0
        await with_timeout(FallingEdge(dut.audio_pin), 110, "us")
        width = 40 if is_pwm else 100 * 16
        assert abs(get_sim_time(unit="ps") - onset - width * CLOCK_PS) < 20_000
        end = onset + (2 * 80 if is_pwm else 2 * 160 * 16) * CLOCK_PS
        await with_timeout(RisingEdge(dut.flash_cs_n), 330, "us")
        assert abs(get_sim_time(unit="ps") - end) < 20_000
        await Timer(25, unit="ns")
        assert_quiet(dut)
        cue = end + CLOCK_PS
    await Timer(30, unit="us")
    assert_quiet(dut)
    assert flash.addresses == [slot * SLOT_SIZE for slot in (10, 10, 11, 11)]


@cocotb.test()
async def pwm_stream_at_16mhz(dut):
    """Measure every pulse in a continuous 8 MHz SPI read at both speeds."""
    memory = {}
    cases = [(6, 80), (7, 160)]
    widths = {}
    for slot, frame in cases:
        # Every nonconstant duty cycle has exactly two edges per frame.
        # The mixed test below checks 0% and 100%, which can merge frames.
        widths[slot] = [frame // 2] * 2 + list(range(1, frame))
        store(memory, slot, b"".join(pwm_frame(w) for w in widths[slot]) + bytes(4))

    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory, miso_delay_ns=35)
    cocotb.start_soon(flash.run())
    for slot, frame in cases:
        await start(dut, slot, fast=(frame == 80))
        dut.ui_in.value = int(dut.ui_in.value) & ~1
        cue = get_sim_time(unit="ps")
        onset = cue + 129 * CLOCK_PS  # 32 command/address bits + 32 data bits, then load
        for i, width in enumerate(widths[slot]):
            expected = onset + i * frame * CLOCK_PS
            await with_timeout(RisingEdge(dut.audio_pin), 12, "us")
            assert abs(get_sim_time(unit="ps") - expected) < 20_000, (frame, i)
            await with_timeout(FallingEdge(dut.audio_pin), 11, "us")
            assert abs(get_sim_time(unit="ps") - expected - width * CLOCK_PS) < 20_000, (frame, i, width)
            assert int(dut.uo_out.value) & 0x7F == SEGMENTS["A"]
        await with_timeout(RisingEdge(dut.flash_cs_n), 6, "us")
        end = onset + len(widths[slot]) * frame * CLOCK_PS
        assert abs(get_sim_time(unit="ps") - end) < 20_000
        await Timer(25, unit="ns")
        assert_quiet(dut)
        await Timer(20, unit="us")  # Released S1 must not issue a second command.
        assert_quiet(dut)
    assert flash.addresses == [slot * SLOT_SIZE for slot, _ in cases]


@cocotb.test()
async def mixed_records_at_16mhz(dut):
    """Check pulse extremes and the duration-one boundary in one SPI read."""
    memory = {}
    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())
    for fast in (False, True):
        frame = 80 if fast else 160
        # Zero-width PWM must not stop the read. Back-to-back 100% frames
        # must not glitch. Only multi-unit notes and rests use melody ticks.
        records = [
            ("A", 0, 1, 1), ("A", 1, 1, 1), ("A", frame, 1, 1),
            ("A", frame, 1, 1), ("A", 0, 1, 1), ("A", 0, 1, 1),
            ("A", 39, 1, 1), ("A", 40, 1, 1), ("A", 160, 1, 1),
            ("R", 0, 2, 16), ("A", 161, 1, 1), ("A", 60, 1, 1),
            ("B", 60, 2, 16), ("A", 60, 2, 16), ("A", frame, 1, 1),
        ]
        store(memory, 8, b"".join(pwm_frame(w) if n == 1 else event(letter, w, n)
                                  for letter, w, n, _ in records) + bytes(4))
        edges = []
        monitor = cocotb.start_soon(record_audio(dut, edges))
        await start(dut, 8, fast)
        dut.ui_in.value = int(dut.ui_in.value) & ~1
        onset = get_sim_time(unit="ps") + 129 * CLOCK_PS
        elapsed = 0
        expected = []
        level = 0
        for letter, width, units, scale in records:
            clocks = frame * units * scale
            if level != int(letter != "R" and width > 0):
                level ^= 1
                expected.append((elapsed, level))
            if scale == 1:
                if 0 < width < frame:
                    level = 0
                    expected.append((elapsed + width, level))
            elif width:
                for offset in range(width * scale, clocks, width * scale):
                    level ^= 1
                    expected.append((elapsed + offset, level))
            elapsed += clocks
        if level:
            expected.append((elapsed, 0))
        await with_timeout(RisingEdge(dut.flash_cs_n), 2, "ms")
        assert abs(get_sim_time(unit="ps") - onset - elapsed * CLOCK_PS) < 20_000
        await Timer(25, unit="ns")
        assert_quiet(dut)
        monitor.cancel()
        assert len(edges) == len(expected) + 1, edges
        for (ns, bit), (tick, want) in zip(edges[1:], expected):
            assert bit == want and abs(ns * 1000 - onset - tick * CLOCK_PS) < 20_000, (ns, tick)
    assert flash.addresses == [8 * SLOT_SIZE] * 2


@cocotb.test()
async def erased_invalid_and_reset(dut):
    memory = {}
    store(memory, 1, bytes(4))
    store(memory, 2, event("E", 0, 25))
    store(memory, 3, event("D", 120, 100) + bytes(4))
    store(memory, 4, event("A", 0, 2) + event("E", 100, 100) + bytes(4))
    dut.uio_in.value = MISO
    await reset(dut, controls=1)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())
    await Timer(300, unit="us")
    assert_quiet(dut)
    assert flash.addresses == []

    # Neither an empty slot nor a bad record after real data should retry.
    store(memory, 6, event("D", 60, 2) + event("E", 0, 25))
    store(memory, 7, event("D", 60, 2))  # Erased word follows.
    slots = (5, 1, 2, 4, 6, 7)
    for slot in slots:
        await start(dut, slot)
        await Timer(400, unit="us")
        assert flash.addresses[-1] == slot * SLOT_SIZE
        assert_quiet(dut)

    await start(dut, 3)
    await Timer(2, unit="us")  # Reset while transmitting the address at 8 MHz.
    assert not int(dut.uio_out.value) & FLASH_CS
    await reset(dut, controls=(3 << 2) | 1)
    await Timer(300, unit="us")
    assert flash.addresses == [slot * SLOT_SIZE for slot in slots]
    assert_quiet(dut)

    await start(dut, 3)
    await audio_rise(dut)
    await check_pitch(dut, 120)
    await reset(dut, controls=(3 << 2) | 1)
    await Timer(300, unit="us")
    assert_quiet(dut)
    assert flash.addresses[-1] == 3 * SLOT_SIZE
    dut.ena.value = 0
    await Timer(3, unit="us")
    assert int(dut.uio_oe.value) == 0, "Inactive design must release the Pmod"


async def forbid_flash_access(dut):
    await ValueChange(dut.flash_control)
    raise AssertionError(f"Flash CS/SCK changed during built-in playback: {dut.flash_control.value}")


async def record_audio(dut, edges):
    """Record the actual chip pin; no clock-rate or PCM-rate polling."""
    edges.append((int(get_sim_time(unit="ns")), int(dut.audio_pin.value)))
    while True:
        await ValueChange(dut.audio_pin)
        edges.append((int(get_sim_time(unit="ns")), int(dut.audio_pin.value)))


def write_pin_wav(edges, onset_ns, duration_ns):
    """Resample the measured pin by holding each level until the next edge."""
    frame_count = duration_ns * SAMPLE_RATE // NS_PER_SECOND
    pcm = bytearray()
    level = 0
    for time_ns, new_level in edges:
        # An edge first affects the sample at or after its timestamp.
        first_sample = ((time_ns - onset_ns) * SAMPLE_RATE + NS_PER_SECOND - 1) // NS_PER_SECOND
        boundary = min(frame_count, max(0, first_sample))
        pcm.extend(bytes([128 + 64 * level]) * (boundary - len(pcm)))
        level = new_level
    pcm.extend(bytes([128 + 64 * level]) * (frame_count - len(pcm)))
    STEVE_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(STEVE_WAV), "wb") as stream:
        stream.setparams((1, 1, SAMPLE_RATE, 0, "NONE", "not compressed"))
        stream.writeframes(pcm)


def written_midi(pitch):
    pitch_classes = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    return 12 * (int(pitch[-1]) + 1) + pitch_classes[pitch[0]] + {"": 0, "#": 1, "b": -1}[pitch[1:-1]]


async def check_builtin_song(dut, fast):
    assert str(dut.flash_control.value) == "10", "Flash must start deselected with SCK low"
    bus_guard = cocotb.start_soon(forbid_flash_access(dut))
    edges = []
    recorder = cocotb.start_soon(record_audio(dut, edges))
    await start(dut, 0, fast)
    # The ROM presents event 0 on the clock after the cue, even if it is a rest.
    onset = (int(get_sim_time(unit="ps")) + CLOCK_PS) // 1000
    await FallingEdge(dut.clk)
    # After the cue an unrelated switch setting must not change source or speed.
    dut.ui_in.value = (63 << 2) | (int(not fast) << 1) | 1

    if GATES:
        # Full-length passes run at RTL. Exercise the
        # actual ROM, first divider reloads and reset at gate level.
        await at_ns(onset + 25)
        assert int(dut.uo_out.value) == 0x80 | SEGMENTS["E"]
        await with_timeout(FallingEdge(dut.audio_pin), 2, "ms")
        assert abs(get_sim_time(unit="ns") - onset - 1_517_000) < 20
        await check_pitch(dut, 1517)
        await reset(dut)
        recorder.cancel()
        bus_guard.cancel()
        return

    # Release through all internal rests, then reassert during the last E4.
    # Neither edge should interrupt the eight bars or select flash early.
    if not fast:
        dut.ui_in.value = 63 << 2 | 2

    # Derive event boundaries from the human-written score, independently of
    # either ROM generator or flash packing. Coalesce the D4 across bars 4–5.
    expected = []
    for token in (SCORE_DIR / "lead.txt").read_text().split():
        pitch, ticks = token.split(":")
        if pitch.startswith("~"):
            previous, previous_ticks, ties = expected.pop()
            assert written_midi(previous) == written_midi(pitch[1:])
            expected.append((previous, previous_ticks + int(ticks), ties + [previous_ticks]))
        else:
            expected.append((pitch, int(ticks), []))

    assert sum(ticks for _, ticks, _ in expected) == 128
    elapsed_ns = 0
    elapsed_ticks = 0

    def boundary_ns(ticks):
        # Round absolute sixteenth-note boundaries to 160 us units at
        # 120 BPM. Rounding each duration separately would accumulate drift.
        units = (ticks * 93_750 + 60) // 120
        return units * (80_000 if fast else 160_000)

    for pitch, ticks, ties in expected:
        begin = onset + elapsed_ns
        await at_ns(begin + 500)
        pins = int(dut.uo_out.value)
        duration_ns = boundary_ns(elapsed_ticks + ticks) - elapsed_ns
        assert pins & 0x7F == SEGMENTS[pitch[0]], pitch
        if pitch == "R":
            assert pins == 0
            rest_edge_count = len(edges)
            final_audio = 0
        else:
            midi = written_midi(pitch)
            half_ns = 1000 * round(500_000 / (440 * 2 ** ((midi - 69) / 12)))
            assert pins & 0x80, f"{pitch} should start high"
            await with_timeout(FallingEdge(dut.audio_pin), 10, "ms")
            assert abs(int(get_sim_time(unit="ns")) - begin - half_ns) < 200, pitch
            for tied_at in ties:
                # A written tie must preserve oscillator phase across the bar.
                after_join = boundary_ns(elapsed_ticks + tied_at) - elapsed_ns + 500
                await at_ns(begin + after_join)
                next_fall = (2 * ((after_join + half_ns) // (2 * half_ns)) + 1) * half_ns
                await with_timeout(FallingEdge(dut.audio_pin), 20, "ms")
                assert abs(int(get_sim_time(unit="ns")) - begin - next_fall) < 200, pitch
            final_audio = 1 - ((duration_ns - 500) // half_ns) % 2
        elapsed_ticks += ticks
        elapsed_ns += duration_ns
        await at_ns(onset + elapsed_ns - 500)
        assert int(dut.uo_out.value) == (final_audio << 7) | SEGMENTS[pitch[0]], pitch
        if pitch == "R":
            assert len(edges) == rest_edge_count, "Audio toggled during a rest"
    assert elapsed_ns == (8 if fast else 16) * NS_PER_SECOND
    if not fast:
        dut.ui_in.value = 1
    # The final pause follows the video timing, outside the written bars.
    await at_ns(onset + elapsed_ns + 500)
    assert_quiet(dut)
    before_rest = len(edges)
    if fast:
        # Release 100 ms into the pause, then chatter back to slot 0.
        # Even a high after 10 ms of low must restart the quiet interval.
        await at_ns(onset + elapsed_ns + 100_000_000)
        for low_us in (200, 200, 200, 10_000):
            dut.ui_in.value = 0
            await Timer(low_us, unit="us")
            dut.ui_in.value = 1
            await Timer(200, unit="us")
            assert_quiet(dut)
        dut.ui_in.value = 0
        await Timer(10_250, unit="us")
        assert_quiet(dut)
        assert len(edges) == before_rest
    else:
        elapsed_ns = 21_180_960_000
        await at_ns(onset + elapsed_ns - 500)
        assert_quiet(dut)
        assert len(edges) == before_rest, "Audio toggled during the closing rest"
        await at_ns(onset + elapsed_ns + 25)
        assert_quiet(dut)
        await at_ns(onset + elapsed_ns + 500)
        assert int(dut.uo_out.value) == 0x80 | SEGMENTS["E"]
        await with_timeout(FallingEdge(dut.audio_pin), 2, "ms")
        assert abs(get_sim_time(unit="ns") - onset - elapsed_ns - 125 - 1_517_000) < 20
    recorder.cancel()
    bus_guard.cancel()
    if not fast:
        await reset(dut, controls=1)
        assert_quiet(dut)
        write_pin_wav(edges, onset, elapsed_ns)
        dut._log.info("Wrote %s from %d transitions on uo_out[7]", STEVE_WAV, len(edges) - 1)


@cocotb.test()
async def builtin_steve_without_flash(dut):
    # No model drives MISO. A missing peripheral must have no effect on slot 0.
    dut.uio_in.value = "00000Z00"
    await reset(dut)
    if not GATES:
        STEVE_WAV.unlink(missing_ok=True)
    await check_builtin_song(dut, fast=False)
    if GATES:
        return
    with wave.open(str(STEVE_WAV), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 1, 48_000)
        assert wav.getnframes() == 1_016_686
        wav.setpos(16 * SAMPLE_RATE)
        silent_frames = wav.getnframes() - wav.tell()
        assert wav.readframes(silent_frames) == bytes([128]) * silent_frames


@cocotb.test()
async def flash_to_builtin_and_back(dut):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "songs.bin"
        subprocess.run([sys.executable, str(SCORE_DIR / "pack.py"), "-o", str(path)], check=True)
        memory = {i: byte for i, byte in enumerate(path.read_bytes()) if byte != 0xFF}
    # Deliberately plant a different song at address zero. The built-in score
    # must still win, even immediately after the flash has been used.
    store(memory, 0, event("F", 716, 2) + bytes(4))
    store(memory, 4, event("C", 200, 2) + bytes(4))
    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())

    await start(dut, 4)
    dut.ui_in.value = int(dut.ui_in.value) & ~1
    onset = await audio_rise(dut)
    await at_ns(onset + 320_300)
    assert_quiet(dut)
    await check_builtin_song(dut, fast=True)
    assert flash.addresses == [4 * SLOT_SIZE]

    for slot, letter, half_us in [(1, "D", 1703), (2, "G", 638)]:
        await start(dut, slot)
        await audio_rise(dut)
        await Timer(200, unit="ns")
        assert int(dut.uo_out.value) & 0x7F == SEGMENTS[letter]
        await check_pitch(dut, half_us)
        await reset(dut)
    assert flash.addresses == [4*SLOT_SIZE, SLOT_SIZE, 2*SLOT_SIZE]


@cocotb.test()
async def flashed_pickup_and_enharmonic_notes(dut):
    # Put the packer's actual slot bytes behind the SPI pins. Db4 and C#4
    # sound identical, but the seven-segment digit follows the written letter.
    with tempfile.TemporaryDirectory() as tmp:
        score = Path(tmp) / "pickup.txt"
        image = Path(tmp) / "slot3.bin"
        score.write_text("R:1 Db4:7 C#4:8\n", encoding="ascii")
        # Use a short packed bar for gate simulation, still long enough to
        # measure both pitches. At 6000 BPM each sixteenth is 2.5 ms.
        bpm = 6000 if GATES else 120
        subprocess.run([sys.executable, str(SCORE_DIR / "pack.py"), "--slot", "3", "--bpm", str(bpm),
                        "-o", str(image), str(score)], check=True)
        memory = {}
        store(memory, 3, image.read_bytes())

    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())
    await start(dut, 3)
    dut.ui_in.value = int(dut.ui_in.value) & ~1
    # The first event starts after shifting the 32-bit header and 32-bit record
    # at 8 MHz, then installing that record on the following project clock.
    first_event_ns = (int(get_sim_time(unit="ps")) + 129 * CLOCK_PS) // 1000
    pickup_ns = 2_560_000 if GATES else 124_960_000
    half_bar_ns = 20_000_000 if GATES else 1_000_000_000
    assert int(dut.uo_out.value) == 0
    await with_timeout(RisingEdge(dut.audio_pin), 126, "ms")
    assert abs(int(get_sim_time(unit="ns")) - first_event_ns - pickup_ns) < 20
    await Timer(200, unit="ns")
    assert int(dut.uo_out.value) & 0x7F == SEGMENTS["D"]
    await check_pitch(dut, 1804)
    await at_ns(first_event_ns + half_bar_ns - 300)
    assert int(dut.uo_out.value) & 0x7F == SEGMENTS["D"]
    await at_ns(first_event_ns + half_bar_ns + 300)
    assert int(dut.uo_out.value) & 0x7F == SEGMENTS["C"]
    await check_pitch(dut, 1804)
    await at_ns(first_event_ns + 2 * half_bar_ns + 300)
    assert_quiet(dut)
    assert flash.addresses == [3 * SLOT_SIZE]


@cocotb.test()
async def display_at_16mhz(dut):
    """Sweep every segment mask with bit 24 both set and clear between notes."""
    memory = {}
    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory, miso_delay_ns=35)
    cocotb.start_soon(flash.run())
    for fast in (False, True):
        frame = 80 if fast else 160
        # E4's half-period has bit 8 set. It must remain a normal score.
        data = event("E", 1517, 2)
        # Each even header deliberately clears the reserved bit. In particular
        # 0x20 must display 0x10, while 0xee and 0xef both display A (0x77).
        for header in range(256):
            width = (frame // 2, 0, frame, 1)[(header >> 1) % 4]
            data += bytes([header, width, 0, 1])
        data += pwm_frame(0) + event("C", 956, 2) + bytes(4)
        store(memory, 9, data)
        await start(dut, 9, fast)
        dut.ui_in.value = int(dut.ui_in.value) & ~1
        await with_timeout(RisingEdge(dut.audio_pin), 12, "us")
        await Timer(25, unit="ns")
        assert int(dut.uo_out.value) == 0x80 | SEGMENTS["E"]
        await Timer(32 * frame * CLOCK_PS, unit="ps")
        for header in range(256):
            mask = header >> 1
            width = (frame // 2, 0, frame, 1)[mask % 4]
            assert int(dut.uo_out.value) == mask | (0x80 if width else 0)
            await Timer((frame - 1) * CLOCK_PS, unit="ps")
            assert int(dut.uo_out.value) == mask | (0x80 if width == frame else 0)
            await Timer(CLOCK_PS, unit="ps")
        assert int(dut.uo_out.value) == SEGMENTS["A"]
        await Timer(frame * CLOCK_PS, unit="ps")
        assert int(dut.uo_out.value) == 0x80 | SEGMENTS["C"]
        await Timer(32 * frame * CLOCK_PS, unit="ps")
        assert_quiet(dut)

@cocotb.test()
async def aquarium_with_external_note(dut):
    """Reset selects the LCD without reserving a slot or disturbing audio."""
    dut.ena.value = 1
    dut.uio_in.value = MISO
    dut.ui_in.value = 0xA8
    dut.rst_n.value = 0
    await Timer(5, unit="us")
    assert int(dut.uo_out.value) == 1
    dut.rst_n.value = 1
    memory = {}
    store(memory, 42, event("C", 100, 10) + bytes(4))
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())
    await start(dut, 42)
    await audio_rise(dut)
    dut.ui_in.value = 0
    await check_pitch(dut, 100)
    # Initial power-up pause. CS stays high and the LCD clock stays low.
    assert int(dut.uo_out.value) & 0x79 == 1
    assert int(dut.uio_oe.value) == 0xFB
    await reset(dut)
    await start(dut, 0)
    await audio_rise(dut)
    await Timer(10, unit="ns")
    assert int(dut.uo_out.value) & 0x7F == SEGMENTS["E"]


@cocotb.test()
async def aquarium_stacked_audio(dut):
    """S2 selects the wiring only during reset. Slot 42 plays at normal speed."""
    dut.ena.value = 1
    dut.uio_in.value = MISO
    dut.ui_in.value = 0xAA
    dut.rst_n.value = 0
    await Timer(5, unit="us")
    assert int(dut.uo_out.value) == 1
    assert int(dut.uio_out.value) == 0x71
    dut.rst_n.value = 1
    memory = {}
    store(memory, 42, event("C", 100, 10) + bytes(4))
    flash = SerialNor(dut, memory, stacked=True)
    cocotb.start_soon(flash.run())
    await start(dut, 42)
    pin = dut.stacked_audio_pin
    await with_timeout(RisingEdge(pin), 300, "us")
    onset = get_sim_time(unit="ns")
    dut.ui_in.value = 0
    await with_timeout(FallingEdge(pin), 110, "us")
    assert abs(get_sim_time(unit="ns") - onset - 100_000) < 200
    assert flash.addresses == [42 * SLOT_SIZE]
    await at_ns(onset + 1_450_000)
    assert int(pin.value) == 1  # Normal tempo, still inside the 1.6 ms note.
    assert int(dut.uo_out.value) & 0xF9 == 1
    await at_ns(onset + 1_601_000)
    assert int(dut.uio_out.value) == 0x71
    await reset(dut)


@cocotb.test()
async def aquarium_silent_direct_flash(dut):
    """AC keeps both RAMs deselected and both reset lines free of audio."""
    dut.ena.value = 1
    dut.uio_in.value = MISO
    dut.ui_in.value = 0xAC
    dut.rst_n.value = 0
    await Timer(5, unit="us")
    assert int(dut.uo_out.value) == 1
    assert int(dut.uio_out.value) == 0xF1
    dut.rst_n.value = 1
    memory = {}
    store(memory, 43, event("C", 100, 10) + bytes(4))
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())
    await start(dut, 43, fast=True)
    dut.ui_in.value = 0xAA  # Changing switches after reset cannot reroute audio.
    for _ in range(20):
        await Timer(50, unit="us")
        # The panel is still in its 51.2 ms hardware reset interval.
        assert int(dut.uo_out.value) & 0xF9 == 1
        assert int(dut.uio_out.value) & 0xF0 == 0xF0
        assert int(dut.uio_oe.value) == 0xFB
    assert flash.addresses == [43 * SLOT_SIZE]
    assert int(dut.uio_out.value) == 0xF1
    await reset(dut, controls=0xAE)  # Adjacent unused pattern selects the digit.
    await start(dut, 0)
    await audio_rise(dut)
    await Timer(10, unit="ns")
    assert int(dut.uo_out.value) == 0x80 | SEGMENTS["E"]
