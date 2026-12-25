#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""session-report.py <run-*.out.log>: what happened in one game: speed, freezes, memory, heat and the moments the player marked.
Writes <run-*>.report.txt next to the log and prints it. Reads only files that a game leaves behind anyway."""
import glob, os, re, sys, time
log = sys.argv[1]
base = log[:-len('.out.log')]
rows, marks, builds, faults, t0 = [], [], [], [], None
esc = re.compile(r'\x1b\[[0-9;]*m')
stat = re.compile(r'\[stats\] ([\d.]+) fps, (\d+) ms/frame: cpu (\d+) idle (\d+) \| draws (\d+) dispatches (\d+)')
gpu = re.compile(r'gpu ([\d.]+) Mcycles, ([\d.]+) ms')
seconds = 0.0
for line in open(log, errors='replace'):
    line = esc.sub('', line)
    if m := stat.search(line):
        g = gpu.search(line)
        rows.append([float(m[1]), int(m[3]), int(m[5]), float(g[1]) if g else 0, float(g[2]) if g else 0])
    elif '[mark]' in line:
        marks.append(len(rows))
    elif m := re.search(r'\[pipelines\] (\d+) built in (\d+) ms .*waited (\d+) times, (\d+) ms \(longest (\d+)\)', line):
        if int(m[5]) >= 100:
            builds.append((len(rows), int(m[5])))
    elif re.search(r'<Critical>|Unhandled|Device lost', line):
        faults.append(line.strip()[:200])
play = [r for r in rows if r[2] > 600]  # menus and loading draw less
out = []
def say(*a): out.append(' '.join(str(x) for x in a))
say('Partita', os.path.basename(base), '-', len(rows), 'misure,', len(play), 'in gioco')
if play:
    f = sorted(r[0] for r in play)
    n = len(f)
    say('fps: media %.1f, 1 su 10 sotto %.1f, massimo %.1f; misure ad almeno 29 fps: %d %%' % (sum(f) / n, f[n // 10], f[-1], 100 * sum(x >= 29 for x in f) // n))
    mean = lambda i: sum(r[i] for r in play) / n
    say('per fotogramma: disegno %.0f ms, GPU %.0f ms (%.1f Mcicli), %d disegni' % (mean(1), mean(4), mean(3), mean(2)))
    slow = [r for r in play if r[0] < 27]
    if slow:
        g = sum(r[4] > r[1] for r in slow)
        say('nelle %d misure sotto 27 fps il freno era la GPU in %d, il disegno in %d' % (len(slow), g, len(slow) - g))
say('attese lunghe per effetti nuovi (100 ms o più):', len(builds), 'la peggiore', max((b[1] for b in builds), default=0), 'ms')
try:
    mem = open(base + '.mem.log').read()
    a = [int(x) for x in re.findall(r'avail=(\d+)', mem)]
    if a: say('memoria disponibile: minimo', min(a), 'MB')
    out += re.findall(r'.*WATCHDOG.*', mem)
except OSError:
    pass
begin = re.search(r'run-(\d{8})-(\d{6})', base)
begin = time.mktime(time.strptime(begin[1] + begin[2], '%Y%m%d%H%M%S')) if begin else 0
end = os.path.getmtime(log)
box = os.path.join(os.path.dirname(log), 'blackbox')
heat = []
for path in sorted(glob.glob(box + '/*.log')):
    if os.path.getmtime(path) < begin: continue
    day = os.path.basename(path)[:8]
    last = -1
    for line in open(path, errors='replace'):
        m = re.match(r'(\d\d):(\d\d):(\d\d) game=\d+ ([\d.]+)C .*?gpu=(\d+)MHz', line)
        if m:
            sec = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
            t = time.localtime(begin); now = t.tm_hour * 3600 + t.tm_min * 60 + t.tm_sec
            if 0 <= (sec - now) % 86400 <= end - begin and day >= time.strftime('%Y%m%d', time.localtime(begin - 86400)):
                heat.append((float(m[4]), int(m[5])))
if heat:
    say('temperatura: media %.0f, massima %.0f gradi; GPU alla massima frequenza nel %d %% del tempo' % (sum(h[0] for h in heat) / len(heat), max(h[0] for h in heat), 100 * sum(h[1] >= 680 for h in heat) // len(heat)))
shots = sorted(p for p in glob.glob(os.path.expanduser('~/.local/share/shadPS4/screenshots/*.png')) if begin <= os.path.getmtime(p) <= end + 5)
say('difetti segnati:', len(marks), '; immagini:', len(shots))
for p in shots[:30] if marks else []: say('  ', p)
out += ['errore: ' + x for x in faults[:5]]
open(base + '.report.txt', 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
