import sys
out = sys.argv[1]; acc = None
for fn in sys.argv[2:]:
    d = bytearray(open(fn, 'rb').read())
    if acc is None: acc = d
    else:
        for i in range(len(d)): acc[i] |= d[i]
open(out, 'wb').write(acc)
n = len(acc)//2; c = acc[:n]
for fl, name in [(1,'op'),(2,'data'),(4,'ppu'),(8,'dma'),(0x10,'snd'),(0x20,'oam')]:
    print(name, sum(1 for b in c if b & fl))
print('any', sum(1 for b in c if b))
