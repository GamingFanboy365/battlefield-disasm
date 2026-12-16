# Generate a furb_cli --input script of random play: random direction holds,
# B (auto-fire) held most of the time, occasional A (loop) and Start (pause).
import random, sys
seed, frames = int(sys.argv[1]), int(sys.argv[2])
style = sys.argv[3] if len(sys.argv) > 3 else 'normal'
r = random.Random(seed)
items = []
f = 200
dirs = ['Up','Down','Left','Right','Up+Left','Up+Right','Down+Left','Down+Right','']
while f < frames:
    n = r.randint(4, 60)
    d = r.choice(dirs)
    btn = []
    if r.random() < 0.85: btn.append('B')          # B held = auto-fire
    if r.random() < 0.05: btn.append('A')          # A = loop-the-loop (uses an R)
    if r.random() < 0.02: btn.append('Start')
    if style == 'select' and r.random() < 0.05: btn.append('Select')
    if style == 'idle' and r.random() < 0.7: btn = []; d = ''
    act = '+'.join([x for x in [d] + btn if x])
    if act:
        items.append(f'{f}-{f+n-1}:{act}')
    f += n
print(';'.join(items))
