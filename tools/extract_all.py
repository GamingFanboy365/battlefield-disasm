#!/usr/bin/env python3
"""Extract every viewable asset of Battle Field from the base ROM in one go.

    python3 tools/extract_all.py [--rom baserom.nes] [--out build/extracted]

Runs, each into its own folder under OUT:
  maps/      tools/extract_maps.py     palettes, background tiles, metatiles,
                                       screen layouts, the 32 stage maps
  sprites/   tools/extract_sprites.py  sprite tiles and every metasprite frame
  samples/   tools/export_samples.py   the 23 ADPCM samples as WAV (15 used, 8 unused)
  unused/    tools/render_unused_screen.py  the other game's screen at $C0000

Everything is derived from the ROM, so it goes under build/ (gitignored) and
must not be committed.  The base ROM's SHA-1 is checked first.
"""
import argparse, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vt369 as V

STEPS = [
    ('maps', 'extract_maps.py', lambda out: ['--out', out]),
    ('sprites', 'extract_sprites.py', lambda out: ['--out', out]),
    ('samples', 'export_samples.py', lambda out: ['--out', out]),
    ('unused', 'render_unused_screen.py', lambda out: ['--out', os.path.join(out, 'other_game_screen.png')]),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--rom', default=os.path.join(V.ROOT, 'baserom.nes'))
    ap.add_argument('--out', default=os.path.join(V.ROOT, 'build', 'extracted'))
    ap.add_argument('--only', action='append', choices=[s[0] for s in STEPS],
                    help='run only this step (repeatable)')
    a = ap.parse_args()
    V.load_prg(a.rom)                      # SHA-1 check before anything is written
    failed = []
    for name, script, args in STEPS:
        if a.only and name not in a.only:
            continue
        out = os.path.join(a.out, name)
        os.makedirs(out, exist_ok=True)
        t = time.time()
        cmd = [sys.executable, '-I', os.path.join(HERE, script), '--rom', a.rom] + args(out)
        r = subprocess.run(cmd, cwd=V.ROOT)
        print('%-8s %s (%.1fs)' % (name, 'ok' if r.returncode == 0 else 'FAILED', time.time() - t))
        if r.returncode:
            failed.append(name)
    if failed:
        sys.exit('failed: ' + ', '.join(failed))
    print('assets written to', a.out)


if __name__ == '__main__':
    main()
