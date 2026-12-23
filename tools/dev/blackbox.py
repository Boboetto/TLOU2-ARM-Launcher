"""blackbox.py <folder>: flight recorder. Writes temperature, memory, clocks, watts and every kernel warning to disk at once,
so that the last seconds before a freeze can be read after the restart. Every 2 s while the game runs, every 15 s otherwise."""
import sys, os, glob, time, subprocess, threading
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
f = open(os.path.join(out, time.strftime('%Y%m%d-%H%M%S.log')), 'a')
lock = threading.Lock()
def put(s):
    with lock:
        f.write(time.strftime('%H:%M:%S ') + s + '\n'); f.flush(); os.fsync(f.fileno())
def rd(p):
    try: return open(p).read().strip()
    except OSError: return ''
def num(p):
    try: return int(rd(p))
    except ValueError: return 0
zones = [(z + '/temp', rd(z + '/type')) for z in glob.glob('/sys/class/thermal/thermal_zone*')]
gpu = (glob.glob('/sys/class/devfreq/*gpu*') or [''])[0]
P = '/sys/class/power_supply/'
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
        f"gpu={num(gpu + '/cur_freq')//1000000}MHz usb={usb:.1f}W battery={bat:+.1f}W {rd(P + 'battery/status')} {rd(P + 'battery/capacity')}%")
    time.sleep(2 if g else 15)
