#!/usr/bin/env python3
"""Copy the non-code banks (graphics, samples, unidentified data) out of the
base ROM into assets/, so that `make` can .incbin them.

    python3 tools/extract_assets.py [baserom.nes]

The base ROM is checked against the known SHA-1 first.
"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import romlayout as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHA1 = 'bc3faf961afef1b5c6df7a901b3b1634c2c1c78b'

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'baserom.nes')
    data = open(path, 'rb').read()
    h = hashlib.sha1(data).hexdigest()
    if h != SHA1:
        sys.exit('%s: SHA-1 %s, expected %s (Battle Field, 1 MiB, mapper 256.13)' % (path, h, SHA1))
    prg = data[16:]
    n = 0
    for b in range(L.NUM_BANKS):
        p = L.asset_path(b)
        if not p:
            continue
        full = os.path.join(ROOT, p)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        chunk = prg[b * L.BANK_SIZE:(b + 1) * L.BANK_SIZE]
        if not os.path.exists(full) or open(full, 'rb').read() != chunk:
            open(full, 'wb').write(chunk)
        n += 1
    print('extracted %d banks into assets/' % n)

if __name__ == '__main__':
    main()
