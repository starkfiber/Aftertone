"""Check exact frame boundaries, stereo values, mix tails and gain."""
from pathlib import Path
import math
import struct
import subprocess
import sys
import tempfile
import wave

app = Path(sys.argv[1]).resolve()

def samples(path):
    data = path.read_bytes()
    at = 8
    while at + 12 <= len(data):
        tag, length = struct.unpack_from(">4sq", data, at)
        at += 12
        if tag == b"desc":
            flags, = struct.unpack_from(">I", data, at + 12)
        if tag == b"data":
            payload = data[at+4:] if length == -1 else data[at+4:at+length]
            return list(struct.iter_unpack("<ff" if flags & 2 else ">ff", payload))
        at += length
    raise ValueError("Missing CAF samples")

def run(*args):
    subprocess.run([app, *args], check=True, capture_output=True, timeout=10)

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    src = root / "source.wav"
    expected = [(i % 1000, -(i % 700)) for i in range(20003)]
    with wave.open(str(src), "wb") as output:
        output.setparams((2, 2, 48000, 0, "NONE", ""))
        output.writeframes(b"".join(struct.pack("<hh", *frame) for frame in expected))
    expected = [(l/32768, r/32768) for l, r in expected]
    halves = root / "halves"
    run("split", src, "8211", halves)
    assert samples(halves/"01.caf") == expected[:8211]
    assert samples(halves/"02.caf") == expected[8211:]
    joined = root / "joined.caf"
    run("join", halves/"01.caf", halves/"02.caf", joined)
    assert samples(joined) == expected
    part = root / "clip.caf"
    run("trim", joined, "8210", "8213", part)
    assert samples(part) == expected[8210:8213]
    mixed = root / "mix.caf"
    run("mix", part, joined, mixed)
    mix = samples(mixed)
    assert mix == [tuple((x + (expected[8210+i][c] if i < 3 else 0))/2
                         for c, x in enumerate(frame)) for i, frame in enumerate(expected)]
    master = root / "master.caf"
    run("normalize", mixed, master)
    assert math.isclose(max(abs(x) for frame in samples(master) for x in frame),
                        10**(-1/20), rel_tol=1e-6)
    before = joined.read_bytes()
    assert subprocess.run([app, "normalize", mixed, joined], capture_output=True).returncode
    assert joined.read_bytes() == before
print("Split, join, trim, mix, normalization and overwrite protection passed.")
