#!/usr/bin/env python3
"""gdis.py <file.gcn>...: disassembles machine code of the PlayStation 4's GPU into <file>.s (text as
LLVM writes it). The operation names come from shadPS4's opcodes.h."""
import os, re, struct, sys

src = open(os.path.expanduser('~/Progetti/TLOU2-ARM/work/shadPS4/src/shader_recompiler/frontend/opcodes.h')).read()
OPS = {}
for m in re.finditer(r'enum class Opcode(\w+) : u32 \{(.*?)\};', src, re.S):
    t = OPS[m[1]] = {}
    n = 0
    for name, val in re.findall(r'^\s*(\w+)\s*(?:=\s*(0x[0-9a-fA-F]+|\d+))?\s*,', re.sub(r'//.*', '', m[2]), re.M):
        n = int(val, 0) if val else n
        t.setdefault(n, name.lower())
        n += 1


def sname(n, count=1):
    if count == 1:
        return {106: 'vcc_lo', 107: 'vcc_hi', 124: 'm0', 126: 'exec_lo', 127: 'exec_hi'}.get(n, f's{n}')
    return {106: 'vcc', 126: 'exec'}.get(n, f's[{n}:{n + count - 1}]') if count == 2 else f's[{n}:{n + count - 1}]'


def operand(n, count, lit):
    if n >= 256:
        return f'v{n - 256}' if count == 1 else f'v[{n - 256}:{n - 257 + count}]'
    if n < 104 or n in (106, 107, 124, 126, 127):
        return sname(n, count)
    if 128 <= n <= 192:
        return str(n - 128)
    if 193 <= n <= 208:
        return str(192 - n)
    if 240 <= n <= 247:
        return ['0.5', '-0.5', '1.0', '-1.0', '2.0', '-2.0', '4.0', '-4.0'][n - 240]
    if n == 255:
        return f'{lit():#x}'
    return {251: 'vccz', 252: 'execz', 253: 'scc'}[n]


def width(op, which):
    """Words of the scalar operand"""
    if which == 's1' and re.search(r's_(lshl|lshr|ashr|bfe)_[biu]64', op) or op == 's_bfm_b64' and which != 'd':
        return 1
    if op in ('s_ff1_i32_b64', 's_bcnt1_i32_b64', 's_bcnt0_i32_b64', 's_flbit_i32_b64', 's_ff0_i32_b64'):
        return 1 if which == 'd' else 2
    return 2 if re.search(r'_[biuf]64(_|$)', op) or 'saveexec' in op or op in ('s_getpc_b64', 's_setpc_b64', 's_swappc_b64') else 1


def disassemble(data):
    words = struct.unpack(f'<{len(data) // 4}I', data[:len(data) // 4 * 4])
    out, i = [], 0
    end = len(words)
    while i < end:
        start = i
        w = words[i]; i += 1

        def lit():
            nonlocal i
            v = words[i]; i += 1
            return v
        try:
            if w >> 23 == 0b101111101:
                op = OPS['SOP1'][w >> 8 & 255]
                s = operand(w & 255, width(op, 's'), lit)
                d = operand(w >> 16 & 127, width(op, 'd'), lit)
                t = f'{op} {d}, {s}' if op not in ('s_setpc_b64',) else f'{op} {s}'
            elif w >> 23 == 0b101111110:
                op = OPS['SOPC'][w >> 16 & 127]
                a = operand(w & 255, 1, lit); t = f'{op} {a}, {operand(w >> 8 & 255, 1, lit)}'
            elif w >> 23 == 0b101111111:
                op = OPS['SOPP'][w >> 16 & 127]
                t = f'{op} {w & 0xffff}'
            elif w >> 28 == 0b1011:
                op = OPS['SOPK'][w >> 23 & 31]
                t = f'{op} {operand(w >> 16 & 127, 1, lit)}, {w & 0xffff:#x}'
            elif w >> 30 == 0b10:
                op = OPS['SOP2'][w >> 23 & 127]
                a = operand(w & 255, width(op, 's0'), lit); b = operand(w >> 8 & 255, width(op, 's1'), lit)
                t = f'{op} {operand(w >> 16 & 127, width(op, "d"), lit)}, {a}, {b}'
            elif w >> 27 == 0b11000:
                op = OPS['SMRD'][w >> 22 & 31]
                n = re.search(r'x(\d+)', op); n = int(n[1]) if n else 1
                base = (w >> 9 & 63) * 2
                off = f'{w & 255}' if w >> 8 & 1 else f'{lit():#x}' if (w & 255) == 255 else sname(w & 255)
                t = f'{op} {sname(w >> 15 & 127, n)}, {sname(base, 4 if "buffer" in op else 2)}, {off}'
            elif w >> 25 == 0b0111111:
                op = OPS['VOP1'][w >> 9 & 255]
                a = operand(w & 511, 1, lit)
                d = w >> 17 & 255
                t = f'{op} {sname(d) if op == "v_readfirstlane_b32" else f"v{d}"}, {a}'
            elif w >> 25 == 0b0111110:
                op = OPS['VOPC'][w >> 17 & 255]
                t = f'{op} vcc, {operand(w & 511, 1, lit)}, v{w >> 9 & 255}'
            elif w >> 31 == 0:
                op = OPS['VOP2'][w >> 25 & 63]
                a = operand(w & 511, 1, lit); d = f'v{w >> 17 & 255}'; b = f'v{w >> 9 & 255}'
                if op == 'v_madmk_f32':
                    t = f'{op} {d}, {a}, {lit():#x}, {b}'
                elif op == 'v_madak_f32':
                    t = f'{op} {d}, {a}, {b}, {lit():#x}'
                elif op == 'v_cndmask_b32':
                    t = f'{op} {d}, {a}, {b}, vcc'
                elif op in ('v_add_i32', 'v_sub_i32', 'v_subrev_i32'):
                    t = f'{op} {d}, vcc, {a}, {b}'
                elif op in ('v_addc_u32', 'v_subb_u32', 'v_subbrev_u32'):
                    t = f'{op} {d}, vcc, {a}, {b}, vcc'
                elif op == 'v_readlane_b32':
                    t = f'{op} {sname(w >> 17 & 255)}, {a}, {operand(w >> 9 & 255, 1, lit)}'
                elif op == 'v_writelane_b32':
                    t = f'{op} {d}, {a}, {operand(w >> 9 & 255, 1, lit)}'
                else:
                    t = f'{op} {d}, {a}, {b}'
            elif w >> 26 == 0b110100:
                x = words[i]; i += 1
                n = w >> 17 & 511
                kind, op = ('VOPC', OPS['VOPC'].get(n)) if n < 256 else ('VOP2', OPS['VOP2'].get(n - 256)) if n < 320 else \
                    ('VOP1', OPS['VOP1'].get(n - 384)) if n >= 384 else ('VOP3', OPS['VOP3'].get(n))
                if op is None:
                    raise KeyError(f'VOP3 {n}')
                b3 = op in ('v_add_i32', 'v_sub_i32', 'v_subrev_i32', 'v_addc_u32', 'v_subb_u32', 'v_subbrev_u32', 'v_mad_u64_u32')
                ab, neg = 0 if b3 else w >> 8 & 7, x >> 29
                def s(k, two=False):
                    t = operand(x >> (9 * k) & 511, 2 if two else 1, lit)
                    t = f'|{t}|' if ab >> k & 1 else t
                    return f'-{t}' if neg >> k & 1 and not t.startswith('-') else f'neg({t})' if neg >> k & 1 else t
                d = f'v{w & 255}'
                if kind == 'VOPC':
                    t = f'{op} {sname(w & 255, 2)}, {s(0)}, {s(1)}'
                elif op == 'v_cndmask_b32':
                    t = f'{op} {d}, {s(0)}, {s(1)}, {s(2, True)}'
                elif b3:
                    t = f'{op} {d}, {sname(w >> 8 & 127, 2)}, {s(0)}, {s(1)}' + (f', {s(2, True)}' if op[5] == 'c' or 'subb' in op or 'mad' in op else '')
                elif op in ('v_readlane_b32', 'v_readfirstlane_b32'):
                    t = f'{op} {sname(w & 255)}, {s(0)}' + (f', {s(1)}' if 'lane_b32' == op[-8:] and op == 'v_readlane_b32' else '')
                elif kind == 'VOP1':
                    t = f'{op} {d}, {s(0)}'
                elif kind == 'VOP2':
                    t = f'{op} {d}, {s(0)}, {s(1)}'
                else:
                    two = re.match(r'v_(mul_lo|mul_hi|lshl_b64|lshr_b64|ashr_i64|ldexp|add_f64|mul_f64|min_f64|max_f64)', op)
                    t = f'{op} {d}, {s(0)}, {s(1)}' + ('' if two else f', {s(2)}')
                if not b3 and w >> 11 & 1:
                    t += ' clamp'
                t += ['', ' mul:2', ' mul:4', ' div:2'][x >> 27 & 3]
            elif w >> 26 == 0b110110:
                x = words[i]; i += 1
                op = OPS['DS'][w >> 18 & 255]
                n = 2 if op.endswith('64') else 1
                two = bool(re.search(r'(read|write)2', op))
                v = lambda r, c: f'v{r}' if c == 1 else f'v[{r}:{r + c - 1}]'
                d, a, d0, d1 = x >> 24, x & 255, x >> 8 & 255, x >> 16 & 255
                if 'swizzle' in op:
                    t = f'{op} v{d}, v{a}'
                elif 'read' in op and 'append' not in op:
                    t = f'{op} {v(d, n * (2 if two else 1))}, v{a}'
                elif 'write' in op:
                    t = f'{op} v{a}, {v(d0, n)}' + (f', {v(d1, n)}' if two else '')
                elif '_rtn' in op:
                    t = f'{op} {v(d, n)}, v{a}, {v(d0, n)}'
                else:
                    t = f'{op} v{a}, {v(d0, n)}'
                o0, o1 = w & 255, w >> 8 & 255
                t += f' offset0:{o0} offset1:{o1}' if two else f' offset:{o0 | o1 << 8}'
                t += ' gds' if w >> 17 & 1 else ''
            elif w >> 26 in (0b111000, 0b111010):
                x = words[i]; i += 1
                mt = w >> 26 == 0b111010
                op = OPS['MTBUF'][w >> 16 & 7] if mt else OPS['MUBUF'][w >> 18 & 127]
                n = re.search(r'_x([234])$', op); n = int(n[1]) if n else len(re.search(r'format_(x?y?z?w?)', op)[1]) if 'format' in op else 1
                vd, va = x >> 8 & 255, x & 255
                t = f'{op} {f"v{vd}" if n == 1 else f"v[{vd}:{vd + n - 1}]"}, v{va}, {sname((x >> 16 & 31) * 4, 4)}, {operand(x >> 24, 1, lit)}'
                for bit, word in ((13, 'idxen'), (12, 'offen'), (14, 'glc'), (15, 'addr64')):
                    t += f' {word}' if w >> bit & 1 else ''
                t += (' slc' if x >> 22 & 1 else '') + (' tfe' if x >> 23 & 1 else '')
                t += f' offset:{w & 4095}' if w & 4095 else ''
                if mt:
                    t += f' dfmt:{w >> 19 & 15} nfmt:{w >> 23 & 7}'
            elif w >> 26 == 0b111100:
                x = words[i]; i += 1
                op = OPS['MIMG'][w >> 18 & 127]
                t = f'{op} v{x >> 8 & 255}, v{x & 255}, {sname((x >> 16 & 31) * 4, 8)}, {sname((x >> 21 & 31) * 4, 4)} dmask:{w >> 8 & 15}'
            else:
                raise KeyError(f'{w:#x}')
        except (KeyError, IndexError) as e:
            t = f'unknown_{w:08x} {e!r}'
        enc = ','.join(f'0x{b:02x}' for b in data[start * 4:i * 4])
        out.append(f'\t{t} // encoding: [{enc}] @{start * 4:x}')
        if t.startswith('s_endpgm'):
            # an end that a branch jumps over is not the last one
            far = 0
            for l in out:
                m = re.match(r'\ts_c?branch\w* (\d+) .*\[([^\]]*)\] @([0-9a-f]+)', l)
                if m:
                    k = int(m[1]); k = k - 65536 if k > 32767 else k
                    far = max(far, int(m[3], 16) + 4 + k * 4)
            if far <= start * 4:
                break
    return out


for name in sys.argv[1:]:
    data = open(name, 'rb').read()
    at = 8 if data[:4] == b'\xff\x03\xeb\xbe' else 0  # s_mov_b32 vcc_hi, <where the signature is>
    text = disassemble(data)
    open(name.rsplit('.', 1)[0] + '.s', 'w').write('\n'.join(text) + '\n')
    print(name, len(text), 'instructions,', sum('unknown' in t for t in text), 'unknown', file=sys.stderr)
