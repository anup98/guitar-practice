"""Write the MIDI file the chord ▶ sounds are rendered from: one guitar note every SPACING seconds, from the low E
(MIDI 40) to fret 24 on the high e (88). The site build plays it through the soundfont into guitar-notes.ogg, and the
page slices one note out of it per string. LOW and SPACING are repeated in web/index.html (NOTES_LOW, NOTES_SPACING).
"""

import struct
import sys

LOW, HIGH, SPACING, PROGRAM = 40, 88, 3, 25  # 25 = General MIDI Acoustic Guitar (steel)
TICKS = 480  # per quarter note; at the tempo below a quarter is 1 s, so ticks convert straight to seconds


def vlq(n: int) -> bytes:
    """A MIDI variable-length number: 7 bits per byte, the high bit set on every byte but the last."""
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append(0x80 | (n & 0x7F))
        n >>= 7
    return bytes(reversed(out))


def track() -> bytes:
    events = bytearray()
    events += vlq(0) + b"\xff\x51\x03" + (1_000_000).to_bytes(3, "big")
    events += vlq(0) + bytes([0xC0, PROGRAM])
    gap = TICKS // 4  # the last quarter second of each slot is silence, so a note's release never runs into the next
    for i, note in enumerate(range(LOW, HIGH + 1)):
        events += vlq(gap if i else 0) + bytes([0x90, note, 100])
        events += vlq(SPACING * TICKS - gap) + bytes([0x80, note, 0])
    events += vlq(gap) + b"\xff\x2f\x00"
    return bytes(events)


if __name__ == "__main__":
    assert vlq(0) == b"\x00" and vlq(0x7F) == b"\x7f" and vlq(0x80) == b"\x81\x00" and vlq(1320) == b"\x8a\x28"
    body = track()
    with open(sys.argv[1], "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, TICKS))
        f.write(b"MTrk" + struct.pack(">I", len(body)) + body)
