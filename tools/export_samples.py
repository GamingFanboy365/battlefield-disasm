#!/usr/bin/env python3
"""Decode the ROM's ADPCM samples to WAV files.

    python3 tools/export_samples.py [--rate 8002] [--out build/samples]

A sample is a run of 25-byte frames: a header byte, then 24 data bytes
(48 nibbles, low nibble first).  A header of $FF ends the sample.  The
decoding is done by the VT369's ADPCM unit (sound CPU registers $2400-$2404);
the model below (step table, predictor modes, header bits 6/7 changing the
scale for the second half of a frame) follows the Furbtendulator emulator's
ADPCM_VT369.cpp.

Two groups are exported:
  used_NN    the 15 samples of SampleTable (3B:6187), ROM $80000-$BD3D7
  unused_N   8 samples nothing in the program refers to, ROM $D4000-$E45D8
             (see docs/unused.md)

The default rate, 8002 Hz, is what the emulator plays: the sound CPU's timer
is loaded with $FAC2 (1342 counts per nibble).  Real hardware is unverified.
"""
import argparse, os, sys, wave
from array import array

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STEP = [
    [0, 14, 28, 42, 56, 70, 84, 97, -111, -97, -84, -70, -56, -42, -28, -14],
    [0, 13, 26, 39, 52, 65, 78, 91, -104, -91, -78, -65, -52, -39, -26, -13],
    [0, 11, 21, 32, 43, 54, 64, 75, -86, -75, -64, -54, -43, -32, -21, -11],
    [0, 9, 18, 27, 35, 44, 53, 62, -71, -62, -53, -44, -35, -27, -18, -9],
    [0, 7, 13, 20, 27, 34, 40, 47, -54, -47, -40, -34, -27, -20, -13, -7],
    [0, 6, 11, 17, 22, 28, 33, 39, -44, -39, -33, -28, -22, -17, -11, -6],
    [0, 5, 9, 14, 18, 23, 27, 32, -36, -32, -27, -23, -18, -14, -9, -5],
    [0, 4, 8, 11, 15, 19, 23, 26, -30, -26, -23, -19, -15, -11, -8, -4],
    [0, 3, 6, 9, 12, 15, 17, 20, -23, -20, -17, -15, -12, -9, -6, -3],
    [0, 2, 5, 7, 10, 12, 14, 17, -19, -17, -14, -12, -10, -7, -5, -2],
    [0, 2, 4, 6, 8, 10, 12, 14, -16, -14, -12, -10, -8, -6, -4, -2],
    [0, 2, 3, 5, 6, 8, 10, 11, -13, -11, -10, -8, -6, -5, -3, -2],
    [0, 1, 2, 4, 5, 6, 7, 9, -10, -9, -7, -6, -5, -4, -2, -1],
    [0, 1, 2, 3, 4, 5, 6, 7, -8, -7, -6, -5, -4, -3, -2, -1],
    [0, 1, 2, 3, 3, 4, 5, 6, -7, -6, -5, -4, -3, -3, -2, -1],
    [0, 1, 1, 2, 3, 4, 4, 5, -6, -5, -4, -4, -3, -2, -1, -1],
]

# start of each group; samples follow each other, each ending with a $FF header
GROUPS = [('used', 0x80000, 15), ('unused', 0xD4000, 8)]


def s8(v):
    v &= 0xFF
    return v - 256 if v > 127 else v


def decode(rom, start):
    """Return (end offset of the $FF header, list of signed 8-bit outputs)."""
    out = []
    y1 = y2 = 0
    o = start
    while rom[o] != 0xFF:
        head, data = rom[o], rom[o + 1:o + 25]
        for pos in range(48):
            nib = (data[pos >> 1] >> (4 if pos & 1 else 0)) & 0xF
            row = head - (1 if pos >= 24 and head & 0x40 else 0) + (2 if pos >= 24 and head & 0x80 else 0)
            step = STEP[row & 0xF][nib]
            mode = head >> 4 & 3
            if mode == 0:
                v = step
            elif mode == 1:
                v = step + y1
            elif mode == 2:
                v = step + 2 * y1 - y2
            else:
                v = step + y1 - (y2 >> 1)
            v = s8(v)                  # the emulator wraps on overflow
            y2, y1 = y1, v
            out.append(v)
        o += 25
    return o, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom', default=os.path.join(ROOT, 'baserom.nes'))
    ap.add_argument('--rate', type=int, default=8002)
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'samples'))
    a = ap.parse_args()
    rom = open(a.rom, 'rb').read()[16:]
    os.makedirs(a.out, exist_ok=True)
    for name, start, count in GROUPS:
        o = start
        for i in range(count):
            end, pcm = decode(rom, o)
            path = os.path.join(a.out, '%s_%02d_%05X.wav' % (name, i, o))
            with wave.open(path, 'wb') as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(a.rate)
                w.writeframes(array('h', [v * 256 for v in pcm]).tobytes())
            print('%-8s %2d  $%05X-$%05X  %5d frames  %5.2f s  %s' % (
                name, i, o, end, (end - o) // 25, len(pcm) / a.rate, os.path.relpath(path)))
            o = end + 1


if __name__ == '__main__':
    main()
