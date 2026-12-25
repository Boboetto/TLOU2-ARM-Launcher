#!/usr/bin/env python3
"""gcn2cpp.py <file.s> <name>: C++ (for gcn_wave.h) from the disassembled machine code of a compute
shader (gdis.sh). Every scalar register is a word, every vector register 64 of them; branches stay
branches, a barrier leaves the function and comes back to the same place."""
import re, sys

lines = []
addr = 0
for l in open(sys.argv[1]):
    m = re.match(r'\s+(\S+)\s*(.*?)\s*(?:;|//) encoding: \[(.*)\]', l)
    if not m:
        continue
    size = len(m[3].split(','))
    lines.append((addr, size, m[1], m[2]))
    addr += size
name = sys.argv[2]
# Nothing but tables and the signature behind the last end that no branch jumps over.
targets = set()
for a, size, op, rest in lines:
    if op.startswith('s_cbranch') or op == 's_branch':
        d = int(rest.split()[0], 0)
        d = d - 65536 if d > 32767 else d
        targets.add(a + 4 + d * 4)
end = None
for a, size, op, rest in lines:
    if op == 's_endpgm' and not any(t > a for t in targets):
        end = a
        break
code = [x for x in lines if x[0] <= end]

SPECIAL = {'vcc': 106, 'vcc_lo': 106, 'vcc_hi': 107, 'm0': 124, 'exec': 126, 'exec_lo': 126, 'exec_hi': 127}
unknown = {}
max_v = 0


def split(rest):
    out, depth, cur = [], 0, ''
    for c in rest:
        if c in '[(':
            depth += 1
        if c in '])':
            depth -= 1
        if c == ',' and depth == 0:
            out.append(cur.strip()); cur = ''
        else:
            cur += c
    if cur.strip():
        out.append(cur.strip())
    return out


def sreg(t):
    if t in SPECIAL:
        return SPECIAL[t]
    m = re.fullmatch(r's(\d+)|s\[(\d+)(?::\d+)?\]', t)
    return int(m[1] or m[2]) if m else None


def vreg(t):
    global max_v
    m = re.fullmatch(r'v(\d+)|v\[(\d+)(?::(\d+))?\]', t)
    if not m:
        return None
    n = int(m[1] or m[2])
    max_v = max(max_v, int(m[3] or n))
    return n


def const32(t):
    import struct
    if re.fullmatch(r'-?\d+', t):
        return int(t) & 0xffffffff
    if re.fullmatch(r'0x[0-9a-fA-F]+', t):
        return int(t, 16) & 0xffffffff
    if re.fullmatch(r'-?\d+\.\d*(e[-+]?\d+)?', t):
        return struct.unpack('<I', struct.pack('<f', float(t)))[0]
    return None


def s32(t):
    """A scalar source of 32 bits"""
    r = sreg(t)
    if r is not None:
        return f'w.s[{r}]'
    c = const32(t)
    if c is not None:
        return f'{c:#x}u'
    if t in ('scc', 'src_scc'):
        return 'w.scc'
    if t in ('vccz', 'src_vccz'):
        return 'u32(w.S64(VccLo) == 0)'
    if t in ('execz', 'src_execz'):
        return 'u32(w.S64(ExecLo) == 0)'
    raise KeyError('operand ' + t)


def s64(t):
    r = sreg(t)
    if r is not None:
        return f'w.S64({r})'
    if re.fullmatch(r'-?\d+', t):
        return f'u64(s64({int(t)}))'
    c = const32(t)
    if c is not None:
        return f'u64({c:#x}u)'
    raise KeyError('operand64 ' + t)


def vsrc(t):
    """A source per lane, with the signs changed where the text says so"""
    neg = ab = False
    if t.startswith('-') and not re.fullmatch(r'-[\d.]+(e[-+]?\d+)?', t):
        neg = True; t = t[1:]
    m = re.fullmatch(r'\|(.*)\|', t) or re.fullmatch(r'abs\((.*)\)', t)
    if m:
        ab = True; t = m[1]
    m = re.fullmatch(r'neg\((.*)\)', t)
    if m:
        neg = True; t = m[1]
    r = vreg(t)
    e = f'V{{w.v[{r}]}}' if r is not None else f'C{{{s32(t)}}}'
    if neg or ab:
        T = 'V' if r is not None else 'C'
        e = f'Mod<{T}, {str(ab).lower()}, {str(neg).lower()}>{{{e}}}'
    return e


# (number of sources, value) of the operations per lane; x, y, z are words
f = lambda s: re.sub(r'\b([xyz])f\b', r'F(\1)', s)
V = {
    'v_mov_b32': (1, 'x'),
    'v_add_f32': (2, 'B(xf + yf)'), 'v_sub_f32': (2, 'B(xf - yf)'), 'v_subrev_f32': (2, 'B(yf - xf)'),
    'v_mul_f32': (2, 'B(xf * yf)'), 'v_mul_legacy_f32': (2, 'B(MulLegacy(xf, yf))'),
    'v_min_f32': (2, 'B(MinF(xf, yf))'), 'v_max_f32': (2, 'B(MaxF(xf, yf))'),
    'v_min_legacy_f32': (2, 'B(xf < yf ? xf : yf)'), 'v_max_legacy_f32': (2, 'B(xf >= yf ? xf : yf)'),
    'v_mad_f32': (3, 'B(xf * yf + zf)'), 'v_madak_f32': (3, 'B(xf * yf + zf)'),
    'v_madmk_f32': (3, 'B(xf * yf + zf)'), 'v_mad_legacy_f32': (3, 'B(MulLegacy(xf, yf) + zf)'),
    'v_fma_f32': (3, 'B(__builtin_fmaf(xf, yf, zf))'),
    'v_min3_f32': (3, 'B(MinF(MinF(xf, yf), zf))'), 'v_max3_f32': (3, 'B(MaxF(MaxF(xf, yf), zf))'),
    'v_med3_f32': (3, 'B(Med3(xf, yf, zf))'),
    'v_rcp_f32': (1, 'B(1.0f / xf)'), 'v_rcp_iflag_f32': (1, 'B(1.0f / xf)'),
    'v_rsq_f32': (1, 'B(1.0f / __builtin_sqrtf(xf))'), 'v_sqrt_f32': (1, 'B(__builtin_sqrtf(xf))'),
    'v_rcp_legacy_f32': (1, 'B(xf == 0.0f ? 0.0f : 1.0f / xf)'),
    'v_rcp_clamp_f32': (1, 'B(MaxF(MinF(1.0f / xf, 3.4028235e38f), -3.4028235e38f))'),
    'v_rsq_clamp_f32': (1, 'B(MinF(1.0f / __builtin_sqrtf(xf), 3.4028235e38f))'),
    'v_rsq_legacy_f32': (1, 'B(xf == 0.0f ? 0.0f : 1.0f / __builtin_sqrtf(xf))'),
    'v_fract_f32': (1, 'B(MinF(xf - __builtin_floorf(xf), 0.99999994f))'),
    'v_floor_f32': (1, 'B(__builtin_floorf(xf))'), 'v_ceil_f32': (1, 'B(__builtin_ceilf(xf))'),
    'v_trunc_f32': (1, 'B(__builtin_truncf(xf))'), 'v_rndne_f32': (1, 'B(__builtin_roundevenf(xf))'),
    'v_cvt_f32_i32': (1, 'B(float(s32(x)))'), 'v_cvt_f32_u32': (1, 'B(float(x))'),
    'v_cvt_i32_f32': (1, 'u32(ToInt(xf))'), 'v_cvt_u32_f32': (1, 'ToUint(xf)'),
    'v_cvt_flr_i32_f32': (1, 'u32(ToInt(__builtin_floorf(xf)))'),
    'v_cvt_rpi_i32_f32': (1, 'u32(ToInt(__builtin_floorf(xf + 0.5f)))'),
    'v_and_b32': (2, 'x & y'), 'v_or_b32': (2, 'x | y'), 'v_xor_b32': (2, 'x ^ y'), 'v_not_b32': (1, '~x'),
    'v_lshl_b32': (2, 'x << (y & 31)'), 'v_lshlrev_b32': (2, 'y << (x & 31)'),
    'v_lshr_b32': (2, 'x >> (y & 31)'), 'v_lshrrev_b32': (2, 'y >> (x & 31)'),
    'v_ashr_i32': (2, 'u32(s32(x) >> (y & 31))'), 'v_ashrrev_i32': (2, 'u32(s32(y) >> (x & 31))'),
    'v_min_u32': (2, 'x < y ? x : y'), 'v_max_u32': (2, 'x > y ? x : y'),
    'v_min_i32': (2, 'u32(s32(x) < s32(y) ? s32(x) : s32(y))'), 'v_max_i32': (2, 'u32(s32(x) > s32(y) ? s32(x) : s32(y))'),
    'v_mul_lo_i32': (2, 'x * y'), 'v_mul_lo_u32': (2, 'x * y'),
    'v_mul_hi_u32': (2, 'u32(u64{x} * y >> 32)'), 'v_mul_hi_i32': (2, 'u32(u64(s64(s32(x)) * s32(y)) >> 32)'),
    'v_mul_u32_u24': (2, '(x & 0xffffff) * (y & 0xffffff)'),
    'v_mul_i32_i24': (2, 'u32((s32(x << 8) >> 8) * (s32(y << 8) >> 8))'),
    'v_mad_u32_u24': (3, '(x & 0xffffff) * (y & 0xffffff) + z'),
    'v_mad_i32_i24': (3, 'u32((s32(x << 8) >> 8) * (s32(y << 8) >> 8)) + z'),
    'v_bfe_u32': (3, '(z & 31) == 0 ? 0u : x << ((32 - (z & 31) - (y & 31)) & 31) >> (32 - (z & 31))' ),
    'v_bfi_b32': (3, '(x & y) | (~x & z)'),
    'v_alignbit_b32': (3, 'u32((u64{x} << 32 | y) >> (z & 31))'),
    'v_bfrev_b32': (1, '__builtin_bitreverse32(x)'),
    'v_ffbl_b32': (1, 'x ? u32(__builtin_ctz(x)) : ~0u'), 'v_ffbh_u32': (1, 'x ? u32(__builtin_clz(x)) : ~0u'),
    'v_min3_u32': (3, 'std::min(std::min(x, y), z)'), 'v_max3_u32': (3, 'std::max(std::max(x, y), z)'),
    'v_bcnt_u32_b32': (2, 'u32(__builtin_popcount(x)) + y'),
    'v_log_f32': (1, 'B(__builtin_log2f(xf))'), 'v_exp_f32': (1, 'B(__builtin_exp2f(xf))'),
    'v_sin_f32': (1, 'B(__builtin_sinf(xf * 6.2831853f))'), 'v_cos_f32': (1, 'B(__builtin_cosf(xf * 6.2831853f))'),
    'v_cvt_f32_ubyte0': (1, 'B(float(x & 255))'), 'v_cvt_f32_ubyte1': (1, 'B(float(x >> 8 & 255))'),
    'v_cvt_f32_ubyte2': (1, 'B(float(x >> 16 & 255))'), 'v_cvt_f32_ubyte3': (1, 'B(float(x >> 24))'),
    'v_bfe_i32': (3, 'BfeI(x, y, z)'),
    'v_sad_u32': (3, '(x > y ? x - y : y - x) + z'),
}
V['v_bfe_u32'] = (3, '(x >> (y & 31)) & ((1u << (z & 31)) - 1)')
CARRY = {
    'v_add_i32': ('x + y', 'x + y < x'), 'v_add_u32': ('x + y', 'x + y < x'),
    'v_sub_i32': ('x - y', 'x < y'), 'v_sub_u32': ('x - y', 'x < y'),
    'v_subrev_i32': ('y - x', 'y < x'), 'v_subrev_u32': ('y - x', 'y < x'),
}
REL_F = {'f': 'false', 'lt': 'xf < yf', 'eq': 'xf == yf', 'le': 'xf <= yf', 'gt': 'xf > yf', 'lg': 'xf < yf || xf > yf',
         'ge': 'xf >= yf', 'o': 'xf == xf && yf == yf', 'u': 'xf != xf || yf != yf', 'nge': '!(xf >= yf)',
         'nlg': '!(xf < yf || xf > yf)', 'ngt': '!(xf > yf)', 'nle': '!(xf <= yf)', 'neq': '!(xf == yf)', 'nlt': '!(xf < yf)', 'tru': 'true'}
REL_I = {'f': 'false', 'lt': '<', 'eq': '==', 'le': '<=', 'gt': '>', 'ne': '!=', 'lg': '!=', 'ge': '>=', 't': 'true'}

labels = {t: i for i, t in enumerate(sorted(targets)) if t <= end}
barriers = 0
out = []
emit = out.append

SOP2_32 = {
    's_add_u32': ('u32(x + y)', 'x + y < x'), 's_sub_u32': ('x - y', 'x < y'),
    's_add_i32': ('x + y', '(~(x ^ y) & (x ^ r)) >> 31'), 's_sub_i32': ('x - y', '((x ^ y) & (x ^ r)) >> 31'),
    's_and_b32': ('x & y', 'r != 0'), 's_or_b32': ('x | y', 'r != 0'), 's_xor_b32': ('x ^ y', 'r != 0'),
    's_andn2_b32': ('x & ~y', 'r != 0'), 's_orn2_b32': ('x | ~y', 'r != 0'), 's_nand_b32': ('~(x & y)', 'r != 0'),
    's_nor_b32': ('~(x | y)', 'r != 0'), 's_xnor_b32': ('~(x ^ y)', 'r != 0'),
    's_lshl_b32': ('x << (y & 31)', 'r != 0'), 's_lshr_b32': ('x >> (y & 31)', 'r != 0'),
    's_ashr_i32': ('u32(s32(x) >> (y & 31))', 'r != 0'),
    's_min_u32': ('x < y ? x : y', 'x < y'), 's_max_u32': ('x > y ? x : y', 'x > y'),
    's_min_i32': ('s32(x) < s32(y) ? x : y', 's32(x) < s32(y)'), 's_max_i32': ('s32(x) > s32(y) ? x : y', 's32(x) > s32(y)'),
    's_mul_i32': ('x * y', None), 's_bfm_b32': ('((1u << (x & 31)) - 1) << (y & 31)', None),
    's_cselect_b32': ('w.scc ? x : y', None),
    's_addc_u32': ('x + y + w.scc', 'u64{x} + y + w.scc > 0xffffffffu'),
    's_subb_u32': ('x - y - w.scc', 'u64{x} < u64{y} + w.scc'),
    's_bfe_u32': ('(y >> 16 & 127) == 0 ? 0u : (y >> 16 & 127) >= 32 ? x >> (y & 31) : x >> (y & 31) & ((1u << (y >> 16 & 127)) - 1)', 'r != 0'),
}
SOP2_64 = {
    's_and_b64': 'x & y', 's_or_b64': 'x | y', 's_xor_b64': 'x ^ y', 's_andn2_b64': 'x & ~y', 's_orn2_b64': 'x | ~y',
    's_nand_b64': '~(x & y)', 's_nor_b64': '~(x | y)', 's_xnor_b64': '~(x ^ y)',
}
SAVEEXEC = {'and': 'x & e', 'or': 'x | e', 'xor': 'x ^ e', 'andn2': 'x & ~e', 'orn2': 'x | ~e', 'nand': '~(x & e)', 'nor': '~(x | e)', 'xnor': '~(x ^ e)'}


def set64(d, value):
    return f'SetExec(w, {value});' if d == 126 else f'w.SetS64({d}, {value});'


def set32(d, value):
    s = f'w.s[{d}] = {value};'
    return s + ' Spread(w.S64(ExecLo), w.m);' if d in (126, 127) else s


def translate(a, size, op, rest):
    global barriers
    mods = re.findall(r'\b(clamp|mul:2|mul:4|div:2)\b', rest)
    rest = re.sub(r'\s+(clamp|mul:2|mul:4|div:2)\b', '', rest)
    base = re.sub(r'_e(32|64)$', '', op)
    if op in ('s_nop', 's_waitcnt', 's_inst_prefetch', 's_sendmsg', 's_setprio', 's_ttracedata', 's_dcache_inv'):
        return ''
    if op == 's_endpgm':
        return 'w.done = true; return;'
    if op == 's_barrier':
        barriers += 1
        return f'w.pc = {barriers}; return; B{barriers}:;'
    if op == 's_branch' or op.startswith('s_cbranch'):
        d = int(rest.split()[0], 0)
        d = d - 65536 if d > 32767 else d
        to = f'goto L{labels[a + 4 + d * 4]};'
        cond = {'s_branch': '', 's_cbranch_scc0': 'if (!w.scc) ', 's_cbranch_scc1': 'if (w.scc) ',
                's_cbranch_vccz': 'if (w.S64(VccLo) == 0) ', 's_cbranch_vccnz': 'if (w.S64(VccLo) != 0) ',
                's_cbranch_execz': 'if (w.S64(ExecLo) == 0) ', 's_cbranch_execnz': 'if (w.S64(ExecLo) != 0) '}[op]
        return cond + to
    # memory
    if op.startswith('buffer_') or op.startswith('tbuffer_'):
        m = re.fullmatch(r'buffer_(load|store)_dword(?:x([234]))?', op)
        if not m:
            raise KeyError(op)
        flags = set(re.findall(r'\b(offen|idxen|glc|slc|tfe|addr64|lds)\b', rest))
        if flags & {'tfe', 'addr64', 'lds'}:
            raise KeyError(op + ' ' + rest)
        off = re.search(r'offset:(0x[0-9a-f]+|\d+)', rest)
        ops = split(re.sub(r'\s+(offen|idxen|glc|slc|offset:\S+)', '', rest))
        both = 'idxen' in flags or 'offen' in flags
        d, ad = vreg(ops[0]), vreg(ops[1]) if both else 0
        r, so = (ops[2], ops[3]) if both else (ops[-2], ops[-1])
        n = int(m[2] or 1)
        vreg(f'v{d + n - 1}')
        return (f"{'Load' if m[1] == 'load' else 'Store'}<{n}, {str('idxen' in flags).lower()}, {str('offen' in flags).lower()}>"
                f"(w, {d}, {ad}, Sharp{{w, {sreg(r)}}}, {s32(so)}, {int(off[1], 0) if off else 0});")
    if op in ('image_store', 'image_load'):
        o = split(rest)
        r, *flags = o[3].split()
        mask = [int(f[6:], 0) for f in flags if f.startswith('dmask:')]
        if len(mask) != 1 or any(not f.startswith('dmask:') and f not in ('glc', 'slc', 'unrm') for f in flags):
            raise KeyError(op + ' ' + rest)
        for k in range(bin(mask[0]).count('1')):
            vreg(f'v{vreg(o[0]) + k}')
        return f"Image{op[6:].capitalize()}(w, {vreg(o[0])}, {vreg(o[1])}, {sreg(o[2])}, {mask[0]});"
    m = re.fullmatch(r's_(buffer_)?load_dword(?:x(\d+))?', op)
    if m:
        ops = split(rest)
        n = int(m[2] or 1)
        d, b = sreg(ops[0]), sreg(ops[1])
        o = sreg(ops[2])
        # on this generation: constants count words, registers bytes
        o = f'w.s[{o}] & ~3u' if o is not None else f'{(const32(ops[2]) * 4) & 0xffffffff}u'
        if m[1]:
            return f'LoadConst<{n}>(w, {d}, Sharp{{w, {b}}}, {o});'
        return f'LoadTable<{n}>(w, {d}, w.S64({b}), {o});'
    if op == 's_memtime':
        return f'w.SetS64({sreg(split(rest)[0])}, 0);'
    if op == 'ds_swizzle_b32':
        o = int(re.search(r'offset:(\d+)', rest)[1])
        ops = split(re.sub(r'\s+offset\S+', '', rest))
        assert o < 0x8000, 'quad swizzle'
        return f'Swizzle(w, {vreg(ops[0])}, {vreg(ops[1])}, {o & 31}, {o >> 5 & 31}, {o >> 10 & 31});'
    if op.startswith('ds_'):
        off = re.search(r'offset:(0x[0-9a-f]+|\d+)', rest)
        off0 = re.search(r'offset0:(0x[0-9a-f]+|\d+)', rest); off1 = re.search(r'offset1:(0x[0-9a-f]+|\d+)', rest)
        num = lambda x: int(x[1], 0) if x else 0
        ops = split(re.sub(r'\s+(offset[01]?:\S+|gds)', '', rest))
        m = re.fullmatch(r'ds_(read|write)(2?)(st64)?_b(32|64)', op)
        if m:
            words = 2 if m[4] == '64' else 1
            unit = words * 4 * (64 if m[3] else 1)
            offs = [num(off0) * unit, num(off1) * unit] if m[2] else [num(off)]
            if m[1] == 'read':
                d, ad = vreg(ops[0]), vreg(ops[1])
                vreg(f'v{d + words * len(offs) - 1}')
                return f'LdsRead<{words}, {len(offs)}>(w, {d}, {ad}, {offs[0]}, {offs[-1]});'
            ad = vreg(ops[0]); src = [vreg(x) for x in ops[1:]]
            return f'LdsWrite<{words}, {len(offs)}>(w, {ad}, {src[0]}, {src[-1]}, {offs[0]}, {offs[-1]});'
        m = re.fullmatch(r'ds_(add|sub|min|max|and|or|xor|inc|dec)(_rtn)?_(u32|i32|b32|f32)', op)
        if m:
            t = m[3]
            e = {'add': 'x + y', 'sub': 'x - y', 'and': 'x & y', 'or': 'x | y', 'xor': 'x ^ y',
                 'min': {'u32': 'x < y ? x : y', 'i32': 'u32(std::min(s32(x), s32(y)))', 'f32': 'B(MinF(F(x), F(y)))'}.get(t),
                 'max': {'u32': 'x > y ? x : y', 'i32': 'u32(std::max(s32(x), s32(y)))', 'f32': 'B(MaxF(F(x), F(y)))'}.get(t),
                 'inc': 'x >= y ? 0u : x + 1', 'dec': 'x == 0 || x > y ? y : x - 1'}[m[1]]
            d = vreg(ops[0]) if m[2] else -1
            ad, src = [vreg(x) for x in (ops[1:3] if m[2] else ops[0:2])]
            return f'LdsAtomic(w, {d}, {ad}, {src}, {num(off)}, [](u32 x, u32 y) {{ return {e}; }});'
        raise KeyError(op)
    if op.startswith('s_'):
        ops = split(rest)
        if op.startswith('s_cmp') or op.startswith('s_bitcmp'):
            x, y = s32(ops[0]), s32(ops[1])
            m = re.fullmatch(r's_cmpk?_(\w+)_(i32|u32)', op)
            if m:
                if op.startswith('s_cmpk') and m[2] == 'i32':
                    c = const32(ops[1]) & 0xffff
                    y = f'{(c - 65536 if c > 32767 else c) & 0xffffffff:#x}u'
                T = 's32' if m[2] == 'i32' else 'u32'
                return f'w.scc = {T}({x}) {REL_I[m[1]]} {T}({y});'
            m = re.fullmatch(r's_bitcmp([01])_b32', op)
            if m:
                return f'w.scc = ({x} >> ({y} & 31) & 1) == {m[1]};'
            raise KeyError(op)
        d = sreg(ops[0])
        if op == 's_movk_i32' or op in ('s_addk_i32', 's_mulk_i32', 's_cmovk_i32'):
            c = const32(ops[1]) & 0xffff
            c = f'{(c - 65536 if c > 32767 else c) & 0xffffffff:#x}u'
            if op == 's_movk_i32':
                return set32(d, c)
            if op == 's_mulk_i32':
                return set32(d, f'w.s[{d}] * {c}')
            if op == 's_cmovk_i32':
                return f'if (w.scc) {{ {set32(d, c)} }}'
            return f'{{ const u32 x = w.s[{d}], y = {c}, r = x + y; w.scc = (~(x ^ y) & (x ^ r)) >> 31; {set32(d, "r")} }}'
        if op == 's_mov_b32':
            return set32(d, s32(ops[1]))
        if op == 's_mov_b64':
            return set64(d, s64(ops[1]))
        if op == 's_cmov_b32':
            return f'if (w.scc) {{ {set32(d, s32(ops[1]))} }}'
        if op == 's_not_b32':
            return f'{{ const u32 r = ~{s32(ops[1])}; w.scc = r != 0; {set32(d, "r")} }}'
        if op == 's_not_b64':
            return f'{{ const u64 r = ~{s64(ops[1])}; w.scc = r != 0; {set64(d, "r")} }}'
        if op == 's_wqm_b64':
            raise KeyError(op)
        m = re.fullmatch(r's_(\w+)_saveexec_b64', op)
        if m:
            return (f'{{ const u64 x = {s64(ops[1])}, e = w.S64(ExecLo), r = {SAVEEXEC[m[1]]}; w.scc = r != 0; '
                    f'{set64(d, "e")} SetExec(w, r); }}')
        if op in SOP2_32:
            e, scc = SOP2_32[op]
            t = f'{{ const u32 x = {s32(ops[1])}, y = {s32(ops[2])}, r = {e}; '
            return t + (f'w.scc = {scc}; ' if scc else '') + set32(d, 'r') + ' }'
        if op in SOP2_64:
            return f'{{ const u64 x = {s64(ops[1])}, y = {s64(ops[2])}, r = {SOP2_64[op]}; w.scc = r != 0; {set64(d, "r")} }}'
        if op == 's_cselect_b64':
            return set64(d, f'w.scc ? {s64(ops[1])} : {s64(ops[2])}')
        if op in ('s_lshl_b64', 's_lshr_b64'):
            return (f'{{ const u64 r = {s64(ops[1])} {"<<" if "lshl" in op else ">>"} ({s32(ops[2])} & 63); '
                    f'w.scc = r != 0; {set64(d, "r")} }}')
        if op == 's_bfm_b64':
            return set64(d, f'((u64{{1}} << ({s32(ops[1])} & 63)) - 1) << ({s32(ops[2])} & 63)')
        one = {'s_ff1_i32_b32': 'x ? u32(std::countr_zero(x)) : ~0u', 's_flbit_i32_b32': 'x ? u32(std::countl_zero(x)) : ~0u',
               's_brev_b32': '__builtin_bitreverse32(x)'}
        if op in one:
            return f'{{ const u32 x = {s32(ops[1])}; {set32(d, one[op])} }}'
        if op == 's_ff1_i32_b64':
            return f'{{ const u64 x = {s64(ops[1])}; {set32(d, "x ? u32(std::countr_zero(x)) : ~0u")} }}'
        if op == 's_bcnt1_i32_b64':
            return f'{{ const u32 r = std::popcount({s64(ops[1])}); w.scc = r != 0; {set32(d, "r")} }}'
        if op == 's_bcnt1_i32_b32':
            return f'{{ const u32 r = std::popcount({s32(ops[1])}); w.scc = r != 0; {set32(d, "r")} }}'
        raise KeyError(op)
    # per lane
    ops = split(rest)
    m = re.fullmatch(r'v_cmp(x?)_(\w+?)_(f32|i32|u32)', base)
    if m:
        ops = ops if len(ops) == 3 else ['vcc'] + ops
        x, y = vsrc(ops[1]), vsrc(ops[2])
        if m[3] == 'f32':
            e = f(REL_F[m[2]])
        else:
            T = 's32' if m[3] == 'i32' else 'u32'
            r = REL_I[m[2]]
            e = r if r in ('true', 'false') else f'{T}(x) {r} {T}(y)'
        cmp = f'Cmp(w, {x}, {y}, [](u32 x, u32 y) {{ return {e}; }})'
        if m[1]:
            return f'{{ const u64 r = {cmp}; {set64(sreg(ops[0]), "r")} SetExec(w, r); }}'
        return set64(sreg(ops[0]), cmp)
    m = re.fullmatch(r'v_cmp(x?)_class_f32', base)
    if m:
        raise KeyError(op)
    if base == 'v_cndmask_b32':
        mask = ops[3] if len(ops) > 3 else 'vcc'
        return f'Select(w, {vreg(ops[0])}, {vsrc(ops[1])}, {vsrc(ops[2])}, {s64(mask)});'
    if base in CARRY:
        ops = ops if len(ops) == 4 else [ops[0], 'vcc'] + ops[1:]
        e, c = CARRY[base]
        return set64(sreg(ops[1]), f'OpCarry(w, {vreg(ops[0])}, {vsrc(ops[2])}, {vsrc(ops[3])}, '
                     f'[](u32 x, u32 y) {{ return {e}; }}, [](u32 x, u32 y) {{ return {c}; }})')
    if base == 'v_movreld_b32':
        return f'Op1(w, ({vreg(ops[0])} + w.s[M0]) & 127, {vsrc(ops[1])}, [](u32 x) {{ return x; }});'
    if base == 'v_movrels_b32':
        return f'Op1(w, {vreg(ops[0])}, V{{w.v[({vreg(ops[1])} + w.s[M0]) & 127]}}, [](u32 x) {{ return x; }});'
    if base in ('v_readfirstlane_b32', 'v_readlane_b32'):
        lane = f'{s32(ops[2])} & 63' if base == 'v_readlane_b32' else 'w.S64(ExecLo) ? std::countr_zero(w.S64(ExecLo)) : 0'
        return set32(sreg(ops[0]), f'w.v[{vreg(ops[1])}][{lane}]')
    if base == 'v_writelane_b32':
        return f'w.v[{vreg(ops[0])}][{s32(ops[2])} & 63] = {s32(ops[1])};'
    if base in ('v_mac_f32', 'v_mac_legacy_f32'):
        e = 'B(F(x) * F(y) + F(z))' if base == 'v_mac_f32' else 'B(MulLegacy(F(x), F(y)) + F(z))'
        ops = ops + [ops[0]]
        n = 3
    elif base in ('v_mbcnt_lo_u32_b32', 'v_mbcnt_hi_u32_b32'):
        return f'Mbcnt<{str("_hi_" in base).lower()}>(w, {vreg(ops[0])}, {s32(ops[1])}, {vsrc(ops[2])});'
    elif base in V:
        n, e = V[base]
        e = f(e)
    else:
        raise KeyError(op)
    if mods:
        assert 'f32' in base, base
        e = f'F({e})'
        for k in mods:
            if k != 'clamp':
                e = f'({e} * {dict([("mul:2", "2.0f"), ("mul:4", "4.0f"), ("div:2", "0.5f")])[k]})'
        e = f'B(Clamp01({e}))' if 'clamp' in mods else f'B({e})'
    src = ', '.join(vsrc(x) for x in ops[1:1 + n])
    args = ', '.join('u32 ' + c for c in 'xyz'[:n])
    return f'Op{n}(w, {vreg(ops[0])}, {src}, []({args}) {{ return {e}; }});'


for a, size, op, rest in code:
    if a in labels:
        emit(f'L{labels[a]}:;')
    try:
        t = translate(a, size, op, rest)
        if t:
            emit('    ' + t)
    except (KeyError, IndexError, AssertionError, TypeError) as e:
        unknown.setdefault(op, []).append((a, rest, repr(e)))
        emit(f'    #error {op} {rest}')
functors = {}
def functor(m):
    k = (m[1], m[2])
    if k not in functors:
        functors[k] = f'{name}_f{len(functors)}'
    return functors[k] + '{}'
out = [re.sub(r'\[\]\(([^)]*)\) \{ return (.*?); \}(?=[,)])', functor, l) for l in out]
if not sys.argv[3:]:
    print('// SPDX-FileCopyrightText: Copyright 2026 shadPS4 Emulator Project\n// SPDX-License-Identifier: GPL-2.0-or-later\n')
    print('#include "video_core/cpu_shaders/gcn_wave.h"\n\nnamespace Gcn {\n')
for (args, e), fn in functors.items():
    kind = 'bool' if re.search(r'^(true|false)$|[<>]=? |[!=]= |^!', e) and '?' not in e and not e.startswith('B(') and '<<' not in e and '>>' not in e and 'u32(' not in e[:4] else 'u32'
    print(f'struct {fn} {{\n    GCN_INLINE {kind} operator()({args}) const {{ return {e}; }}\n}};')
print(f'// {name}: from {len(code)} instructions by gcn2cpp.py')
print(f'void {name}(Wave& w) {{')
print('    switch (w.pc) {')
for i in range(1, barriers + 1):
    print(f'    case {i}: goto B{i};')
print('    default: break;\n    }')
print('\n'.join(out))
print('}')
if not sys.argv[3:]:
    print('\n} // namespace Gcn')
print(f'// registers: {max_v + 1} vector, {barriers} barriers')
for op, l in unknown.items():
    print(f'unknown {op} x{len(l)}: {l[0]}', file=sys.stderr)
print(f'{name}: {len(code)} instructions, {barriers} barriers, {max_v + 1} vector registers, {len(unknown)} unknown kinds', file=sys.stderr)
