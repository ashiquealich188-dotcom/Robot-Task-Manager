"""Smooth distance readings and classify them. Reads lines from stdin or simulates."""
import argparse
import math
import random
import sys
from collections import deque
from statistics import median


def parse_reading(line):
    """Return distance in cm, or None for errors and out-of-range values."""
    try:
        value = float(line.strip())
    except ValueError:
        return None
    return value if math.isfinite(value) and 2 <= value <= 400 else None


def classify(distance, stop=15, warn=40):
    if distance < stop:
        return "STOP"
    return "WARN" if distance < warn else "OK"


def process(lines, window=3):
    """Yield (smoothed distance, state). A median filter removes single spikes."""
    recent = deque(maxlen=window)
    for line in lines:
        value = parse_reading(line)
        if value is None:
            recent.clear()
            yield None, "FAULT"
            continue
        recent.append(value)
        smooth = median(recent)
        yield smooth, classify(smooth)


def simulate(count=30, seed=1):
    """An obstacle approaching the sensor, with noise and a lost echo."""
    rng = random.Random(seed)
    for i in range(count):
        yield "ERR" if i == 12 else f"{max(5, 100 - i * 3.5) + rng.uniform(-1, 1):.1f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate", action="store_true", help="run without hardware")
    args = parser.parse_args()
    source = simulate() if args.simulate else sys.stdin
    for distance, state in process(source):
        shown = "  --  " if distance is None else f"{distance:6.1f}"
        print(f"{shown} cm  {state}", flush=True)


if __name__ == "__main__":
    main()
