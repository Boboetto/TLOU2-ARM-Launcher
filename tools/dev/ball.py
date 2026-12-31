#!/usr/bin/env python3
# ball.py <film.rgb>...: counts single frames with the glow of the sun above Joel (garage, stage efg-prologue-ride-to-jackson)
import sys, os
from PIL import Image, ImageStat
W, H = 160, 90; B = W * H * 3
for f in sys.argv[1:]:
    tot = os.path.getsize(f) // B; fh = open(f, 'rb'); v = []
    for i in range(tot):
        fh.seek(i * B); im = Image.frombytes('RGB', (W, H), fh.read(B)).convert('L').crop((38, 8, 58, 28)); v.append(ImageStat.Stat(im).mean[0])
    s = [i for i in range(1, tot - 1) if v[i] > v[i - 1] + 40 and v[i] > v[i + 1] + 40]
    d = [i for i in range(1, tot - 2) if v[i] > v[i - 1] + 40 and abs(v[i + 1] - v[i]) < 10 and v[i + 1] > v[i + 2] + 40]
    print(os.path.basename(f), tot, 'frames, ball in', len(s), 'single and', len(d), 'double:', s[:12])
