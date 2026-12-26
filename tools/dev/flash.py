# flash.py <film>...: frames whose picture gets darker or brighter for one frame only, in blocks of 16x10 points.
# Counts blocks where a frame differs from both neighbours in the same direction while these agree.
import sys
from PIL import Image
for name in sys.argv[1:]:
    f = open(f'work/light/{name}.rgb', 'rb')
    small = []
    while len(d := f.read(43200)) == 43200:
        small.append(Image.frombytes('RGB', (160, 90), d).convert('L').resize((10, 9), Image.BOX).tobytes())
    n = blocks = 0; worst = []
    for i in range(1, len(small) - 1):
        a, b, c = small[i-1], small[i], small[i+1]
        k = sum(1 for x, y, z in zip(a, b, c) if abs(x-z) <= 2 and min(abs(y-x), abs(y-z)) >= 4 and (y > x) == (y > z))
        if k: n += 1; blocks += k; worst.append((k, i))
    print(name, 'frames', len(small), 'flickering', n, 'blocks', blocks, 'worst', sorted(worst, reverse=True)[:6])
