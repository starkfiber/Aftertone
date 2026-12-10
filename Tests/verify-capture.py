#!/usr/bin/env python3
"""Check that the stereo tones from the test fixture reached the CAF."""
import math
import mmap
import struct
import sys


def chunks(data):
    position = 8
    while position + 12 <= len(data):
        name, length = struct.unpack_from(">4sq", data, position)
        position += 12
        end = len(data) if length == -1 else position + length
        if end < position or end > len(data):
            raise SystemExit("Invalid CAF chunk")
        yield name, position, end
        position = end


def measure(samples, channel, frequency, rate):
    real = 0.0
    imag = 0.0
    for index, frame in enumerate(samples):
        angle = 2 * math.pi * frequency * index / rate
        real += frame[channel] * math.cos(angle)
        imag += frame[channel] * math.sin(angle)
    return 2 * math.hypot(real, imag) / len(samples)


with open(sys.argv[1], "rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
    if data[:4] != b"caff":
        raise SystemExit("Expected a CAF file")
    fields = {name: (start, end) for name, start, end in chunks(data)}
    rate, codec, flags, packet_bytes, packet_frames, channels, bits = struct.unpack_from(
        ">d4s5I", data, fields[b"desc"][0]
    )
    if (rate, codec, flags & 1, packet_bytes, packet_frames, channels, bits) != (
        48000, b"lpcm", 1, 8, 1, 2, 32
    ):
        raise SystemExit("Expected 48 kHz stereo Float32 PCM")
    start, end = fields[b"data"]
    start += 4
    frame_format = "<ff" if flags & 2 else ">ff"
    frames = (end - start) // 8

    for frame in range(0, frames - 4800, 2400):
        offset = start + frame * 8
        values = list(struct.iter_unpack(frame_format, data[offset:offset + 4800 * 8]))
        left = measure(values, 0, 440, rate)
        right = measure(values, 1, 660, rate)
        bleed = max(measure(values, 0, 660, rate), measure(values, 1, 440, rate))
        if min(left, right) > 0.025 and bleed < min(left, right) / 8:
            print(f"Stereo fixture verified at {frame / rate:.3f}s "
                  f"(left 440 Hz, right 660 Hz; {frames:,} saved frames).")
            break
    else:
        raise SystemExit("Stereo fixture could not be identified in the take")
