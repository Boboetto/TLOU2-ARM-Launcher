"""blackbox.py <folder> [ssh host]: flight recorder. Writes temperature, memory, clocks, watts and every kernel warning to disk at once,
so that the last seconds before a freeze can be read after the restart. Every 2 s while the game runs, every 15 s otherwise.
With a host the same lines go there too (blackbox-<date>.log in its home): they still arrive when the disk of this one stops.
"disk=" is how long the disk has kept the last line waiting, "stuck=" the processes that wait for the kernel."""
import sys, os, glob, time, subprocess, threading, queue
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
f = open(os.path.join(out, time.strftime('%Y%m%d-%H%M%S.log')), 'a')
to_disk = queue.Queue(); to_host = queue.Queue(maxsize=2000); waiting = [0.0, 0.0]  # since when; longest wait since the last line
def disk():
    while True:
        lines = [to_disk.get()]
        while not to_disk.empty(): lines.append(to_disk.get())
        waiting[0] = time.monotonic()
        f.write(''.join(lines)); f.flush(); os.fsync(f.fileno())
        waiting[1] = max(waiting[1], time.monotonic() - waiting[0]); waiting[0] = 0.0
def host(name):
    file = 'blackbox-' + time.strftime('%Y%m%d-%H%M%S') + '.log'
    while True:
        p = subprocess.Popen(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o', 'ServerAliveInterval=15', name, 'cat >> ' + file],
                             stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            while True:
                p.stdin.write(to_host.get().encode()); p.stdin.flush()
        except OSError: pass
        p.kill(); p.wait(); time.sleep(60)
threading.Thread(target=disk, daemon=True).start()
if len(sys.argv) > 2: threading.Thread(target=host, args=(sys.argv[2],), daemon=True).start()
def put(s):
    line = time.strftime('%H:%M:%S ') + s + '\n'
    to_disk.put(line)
    if len(sys.argv) > 2 and not to_host.full(): to_host.put(line)
def stuck():
    found = []
    for d in glob.glob('/proc/[0-9]*/stat'):
        try: c = open(d).read()
        except OSError: continue
        if c[c.rfind(')') + 2] == 'D': found.append(c[c.find('(') + 1:c.rfind(')')])
    return ','.join(sorted(found)[:8])
def pressure(what): return rd('/proc/pressure/' + what).split('avg10=')[1].split()[0] if os.path.exists('/proc/pressure/' + what) else '?'
def rd(p):
    try: return open(p).read().strip()
    except OSError: return ''
def num(p):
    try: return int(rd(p))
    except ValueError: return 0
zones = [(z + '/temp', rd(z + '/type')) for z in glob.glob('/sys/class/thermal/thermal_zone*')]
gpu = (glob.glob('/sys/class/devfreq/*gpu*') or [''])[0]
P = '/sys/class/power_supply/'
fan = next((h for h in glob.glob('/sys/class/hwmon/hwmon*') if rd(h + '/name') == 'pwmfan'), '')
def kernel():
    p = subprocess.Popen(['journalctl', '-kf', '-n0', '-o', 'cat', '-p', 'warning'], stdout=subprocess.PIPE, text=True, errors='replace')
    n = 0; last = 0
    for l in p.stdout:
        if time.time() - last > 5: n = 0
        last = time.time(); n += 1
        if n <= 40: put('KERNEL ' + l.rstrip()[:300])
threading.Thread(target=kernel, daemon=True).start()
def game():
    for d in glob.glob('/proc/[0-9]*/cmdline'):
        try: c = open(d, 'rb').read(400).split(b'\0')
        except OSError: continue
        if len(c) > 1 and c[0].endswith(b'/shadps4') and c[1] == b'-g': return d.split('/')[2]
    return ''
while True:
    g = game(); t, z = max(((num(p), n) for p, n in zones), default=(0, ''))
    m = {l.split(':')[0]: int(l.split()[1]) // 1024 for l in open('/proc/meminfo')}
    usb = num(P + 'qcom-battmgr-usb/voltage_now') * num(P + 'qcom-battmgr-usb/current_now') / 1e12 if num(P + 'qcom-battmgr-usb/online') else 0.0
    bat = num(P + 'battery/voltage_now') * num(P + 'battery/current_now') / 1e12
    put(f"game={g or '-'} {t/1000:.1f}C {z} avail={m['MemAvailable']} swapused={m['SwapTotal']-m['SwapFree']} slab={m['Slab']} unrecl={m['SUnreclaim']} "
        f"gpu={num(gpu + '/cur_freq')//1000000}MHz usb={usb:.1f}W battery={bat:+.1f}W {rd(P + 'battery/status')} {rd(P + 'battery/capacity')}% "
        f"fan={rd(fan + '/pwm1')}/{rd(fan + '/fan1_input')}rpm io={pressure('io')} mem={pressure('memory')} disk={max(waiting[1], time.monotonic() - waiting[0] if waiting[0] else 0):.1f}s stuck={stuck()}"); waiting[1] = 0.0
    time.sleep(2 if g else 15)
