# SPDX-License-Identifier: Apache-2.0
"""Pin-level tests of the built-in Steve score and the external SPI song library."""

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
PDM_FILE = STEVE_WAV.with_suffix(".pdm")
SAMPLE_RATE = 48_000


class SerialNor:
    """Model a mode-0 SPI NOR's 03h read command using only bidirectional pins."""

    def __init__(self, dut, contents):
        self.dut = dut
        self.contents = contents  # A sparse {byte address: byte value} mapping.
        self.addresses = []

    async def run(self):
        dut = self.dut
        previous_cs = True
        previous_clk = False
        header = bits = 0
        while True:
            await ValueChange(dut.uio_out)
            # Let gate-level output paths settle before reading the full bus.
            await Timer(100, unit="ns")
            pins = int(dut.uio_out.value)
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
    word = ("RABCDEFG".index(letter) << 29) | (half_period << 16) | duration
    return word.to_bytes(4, "big")


def store(memory, slot, data):
    memory.update((slot * SLOT_SIZE + i, byte) for i, byte in enumerate(data))


def triangle_cycle(half):
    """Predict pulses from the integral of the ramp, independently of RTL."""
    # At sample zero the output is at its peak. Over each following group
    # of H clocks the ramp contributes H-1, H-2, ..., 0 to the integral.
    cycle = bytearray(b"1")
    previous = 0
    for sample in range(1, 2 * half):
        leg, offset = divmod(sample, half)
        integral = leg * half * (half - 1) // 2 + offset * (2 * half - offset - 1) // 2
        total = integral // half
        rising = sample > half
        cycle.append(ord("0") + ((total - previous) ^ rising))
        previous = total
    return bytes(cycle)


async def check_pitch(dut, half_period_us):
    for index, bit in enumerate(triangle_cycle(half_period_us)):
        await FallingEdge(dut.clk)
        assert int(dut.audio_pin.value) == bit - ord("0"), (half_period_us, index)


@cocotb.test()
async def exact_boundaries_and_recue(dut):
    # Literal test vectors independent of the packer, in the top flash slot.
    memory = {}
    store(memory, 63, event("C", 100, 2) + event("R", 0, 1)
          + event("G", 83, 2) + bytes(4))
    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())

    for fast in (False, True):
        await start(dut, 63, fast)
        onset = await audio_rise(dut)
        # Toggle speed and song selection mid-note; both latch on the cue.
        dut.ui_in.value = 1 | (int(not fast) << 1)
        await check_pitch(dut, 100)
        ms = 500_000 if fast else 1_000_000
        for elapsed, letter in [(2*ms-300, "C"), (2*ms+300, "R"),
                                (3*ms-300, "R"), (3*ms+300, "G")]:
            await at_ns(onset + elapsed)
            pins = int(dut.uo_out.value)
            assert pins & 0x7F == SEGMENTS[letter]
            if letter == "R":
                assert pins == 0
        await check_pitch(dut, 83)
        await at_ns(onset + 5*ms - 300)
        assert int(dut.uo_out.value) & 0x7F == SEGMENTS["G"]
        await at_ns(onset + 5*ms + 300)
        assert_quiet(dut)
        # A held cue stays idle after either song and cannot launch slot zero.
        await Timer(300, unit="us")
        assert_quiet(dut)
        assert flash.addresses == [63 * SLOT_SIZE] * (1 + fast)


@cocotb.test()
async def triangle_period_limits(dut):
    # Exercise both ends of the 13-bit range, including a carry out of bit 12.
    memory = {}
    limits = [(1, 1), (2, 8191)]
    for slot, half in limits:
        store(memory, slot, event("A", half, 20) + bytes(4))
    dut.uio_in.value = MISO
    flash = SerialNor(dut, memory)
    await reset(dut)
    cocotb.start_soon(flash.run())
    for slot, half in limits:
        await start(dut, slot)
        await audio_rise(dut)
        await check_pitch(dut, half)
        await reset(dut)


@cocotb.test()
async def erased_invalid_and_reset(dut):
    memory = {}
    store(memory, 1, bytes(4))
    store(memory, 2, event("E", 0, 25))
    store(memory, 3, event("D", 120, 100) + bytes(4))
    dut.uio_in.value = MISO
    await reset(dut, controls=1)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())
    await Timer(300, unit="us")
    assert_quiet(dut)
    assert flash.addresses == []

    # Slot 5 is erased, slot 1 is empty, slot 2 contains a malformed note.
    for slot in (5, 1, 2):
        await start(dut, slot)
        await Timer(300, unit="us")
        assert flash.addresses[-1] == slot * SLOT_SIZE
        assert_quiet(dut)

    await start(dut, 3)
    await Timer(18, unit="us")  # Reset while transmitting the address.
    assert not int(dut.uio_out.value) & FLASH_CS
    await reset(dut, controls=(3 << 2) | 1)
    await Timer(300, unit="us")
    assert flash.addresses == [5*SLOT_SIZE, SLOT_SIZE, 2*SLOT_SIZE]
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


def write_pin_wav(samples):
    """Average the measured 1 MHz pin into 48 kHz frames, then smooth ripple."""
    pcm = bytearray()
    start = 0
    for frame in range(1, len(samples) * SAMPLE_RATE // 1_000_000 + 1):
        end = frame * 1_000_000 // SAMPLE_RATE
        ones = samples.count(b"1", start, end)
        pcm.append(128 + round(64 * ones / (end - start)))
        start = end
    # A short symmetric filter attenuates high-frequency quantization noise.
    padded = bytes([128, 128]) + pcm + bytes([128, 128])
    for i in range(len(pcm)):
        a, b, c, d, e = padded[i:i+5]
        pcm[i] = (a + 4*b + 6*c + 4*d + e + 8) // 16
    with wave.open(str(STEVE_WAV), "wb") as stream:
        stream.setparams((1, 1, SAMPLE_RATE, 0, "NONE", "not compressed"))
        stream.writeframes(pcm)


def written_midi(pitch):
    pitch_classes = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    return 12 * (int(pitch[-1]) + 1) + pitch_classes[pitch[0]] + {"": 0, "#": 1, "b": -1}[pitch[1:-1]]


async def check_builtin_song(dut, fast):
    assert str(dut.flash_control.value) == "10", "Flash must start deselected with SCK low"
    bus_guard = cocotb.start_soon(forbid_flash_access(dut))
    PDM_FILE.parent.mkdir(parents=True, exist_ok=True)
    cue_ns = await start(dut, 0, fast)
    # The ROM presents event 0 on the clock after the cue, even if it is a rest.
    onset = cue_ns + 1_000
    await FallingEdge(dut.clk)
    await Timer(100, unit="ns")
    dut.capture.value = 1
    # After the cue an unrelated switch setting must not change source or speed.
    dut.ui_in.value = (63 << 2) | (int(not fast) << 1) | 1

    # Derive event boundaries from the human-written score, independently of
    # either ROM generator or flash packing. Coalesce the D4 across bars 4–5.
    expected = []
    for token in (SCORE_DIR / "lead.txt").read_text().split():
        pitch, ticks = token.split(":")
        if pitch.startswith("~"):
            previous, previous_ticks = expected.pop()
            assert written_midi(previous) == written_midi(pitch[1:])
            expected.append((previous, previous_ticks + int(ticks)))
        else:
            expected.append((pitch, int(ticks)))

    elapsed_ns = 0
    tick_ns = 62_500_000 if fast else 125_000_000
    for pitch, ticks in expected:
        begin = onset + elapsed_ns
        await at_ns(begin + 500)
        pins = int(dut.uo_out.value)
        duration_ns = ticks * tick_ns
        assert pins & 0x7F == SEGMENTS[pitch[0]], pitch
        elapsed_ns += duration_ns
        await at_ns(onset + elapsed_ns - 500)
        assert int(dut.uo_out.value) & 0x7F == SEGMENTS[pitch[0]], pitch
    await Timer(100, unit="ns")
    dut.capture.value = 0
    assert elapsed_ns == (8 if fast else 16) * 1_000_000_000
    await at_ns(onset + elapsed_ns + 500)
    assert_quiet(dut)
    bus_guard.cancel()
    samples = PDM_FILE.read_bytes()
    PDM_FILE.unlink()
    assert len(samples) == elapsed_ns // 1000
    offset = 0
    for pitch, ticks in expected:
        length = ticks * tick_ns // 1000
        if pitch == "R":
            cycle = b"0"
        else:
            midi = written_midi(pitch)
            half = round(500_000 / (440 * 2 ** ((midi - 69) / 12)))
            cycle = triangle_cycle(half)
        repeats, tail = divmod(length, len(cycle))
        assert samples[offset:offset+length] == cycle * repeats + cycle[:tail], (pitch, offset)
        offset += length
    if not fast:
        write_pin_wav(samples)
        dut._log.info("Wrote %s from %d samples on uo_out[7]", STEVE_WAV, len(samples))


@cocotb.test()
async def builtin_steve_without_flash(dut):
    # No model drives MISO. A missing peripheral must have no effect on slot 0.
    dut.uio_in.value = "00000Z00"
    await reset(dut)
    STEVE_WAV.unlink(missing_ok=True)
    await check_builtin_song(dut, fast=False)
    with wave.open(str(STEVE_WAV), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 1, 48_000)
        assert wav.getnframes() == 768_000


@cocotb.test()
async def flash_to_builtin_and_back(dut):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "songs.bin"
        subprocess.run([sys.executable, str(SCORE_DIR / "pack.py"), "-o", str(path)], check=True)
        memory = {i: byte for i, byte in enumerate(path.read_bytes()) if byte != 0xFF}
    # Deliberately plant a different song at address zero. The built-in score
    # must still win, even immediately after the flash has been used.
    store(memory, 0, event("F", 716, 1) + bytes(4))
    store(memory, 4, event("C", 200, 2) + bytes(4))
    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())

    await start(dut, 4)
    onset = await audio_rise(dut)
    await at_ns(onset + 2_000_300)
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
        subprocess.run([sys.executable, str(SCORE_DIR / "pack.py"), "--slot", "3",
                        "-o", str(image), str(score)], check=True)
        memory = {}
        store(memory, 3, image.read_bytes())

    dut.uio_in.value = MISO
    await reset(dut)
    flash = SerialNor(dut, memory)
    cocotb.start_soon(flash.run())
    cue_ns = await start(dut, 3)
    # The first event starts after shifting the 32-bit header and 32-bit record
    # at 500 kHz, then installing that record on the following project clock.
    first_event_ns = cue_ns + 129_000
    assert int(dut.uo_out.value) == 0
    await with_timeout(RisingEdge(dut.audio_pin), 126, "ms")
    assert abs(int(get_sim_time(unit="ns")) - first_event_ns - 125_000_000) < 200
    await Timer(200, unit="ns")
    assert int(dut.uo_out.value) & 0x7F == SEGMENTS["D"]
    await check_pitch(dut, 1804)
    await at_ns(first_event_ns + 1_000_000_000 - 300)
    assert int(dut.uo_out.value) & 0x7F == SEGMENTS["D"]
    await at_ns(first_event_ns + 1_000_000_000 + 300)
    assert int(dut.uo_out.value) & 0x7F == SEGMENTS["C"]
    await check_pitch(dut, 1804)
    await at_ns(first_event_ns + 2_000_000_000 + 300)
    assert_quiet(dut)
    assert flash.addresses == [3 * SLOT_SIZE]
