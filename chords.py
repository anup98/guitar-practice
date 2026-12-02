"""Detect the chords of a song with Chordino and write them as JSON for the page's live chord display.

Usage: python chords.py <audio.wav> <out.json>
Output: [{"t": seconds, "chord": "Am"}, ...] in time order; "N" means no chord (silence, drums only).
"""

import json
import sys

from chord_extractor.extractors import Chordino


def main(audio: str, out: str) -> None:
    changes = [{"t": round(c.timestamp, 2), "chord": c.chord} for c in Chordino().extract(audio)]
    if not changes:
        sys.exit(f"Chordino found no chords in {audio}")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(changes, f)
    print(f"{len(changes)} chord changes")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
