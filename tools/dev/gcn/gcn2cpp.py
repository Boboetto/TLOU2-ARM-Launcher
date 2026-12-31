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
    return s + ' SetExec(w, w.S64(ExecLo));' if d in (126, 127) else s


# What an instruction means for the lanes, for fuse(): filled in by translate()
info = {}


def note(kind, **more):
    info.clear()
    info.update(kind=kind, **more)


def lanes_of(t):
    """(vector register or None, scalar text, absolute, negative) of a source per lane"""
    e = vsrc(t)
    m = re.fullmatch(r'Mod<[VC], (\w+), (\w+)>\{(.*)\}', e)
    ab, neg = (m[1] == 'true', m[2] == 'true') if m else (False, False)
    e = m[3] if m else e
    m = re.fullmatch(r'V\{w\.v\[(\d+)\]\}', e)
    return (int(m[1]), None, ab, neg) if m else (None, e[2:-1], ab, neg)


def translate(a, size, op, rest):
    global barriers
    info.clear()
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
        note(m[1], n=n, d=d, ad=ad, r=sreg(r), so=s32(so), off=int(off[1], 0) if off else 0,
             plain=flags & {'idxen', 'offen'} == {'idxen'},
             reads=[ad] * ('idxen' in flags or 'offen' in flags) + [ad + 1] * ({'idxen', 'offen'} <= flags)
             + (list(range(d, d + n)) if m[1] == 'store' else []),
             writes=list(range(d, d + n)) if m[1] == 'load' else [])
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
        data = list(range(vreg(o[0]), vreg(o[0]) + bin(mask[0]).count('1')))
        at = [vreg(o[1]) + k for k in range(3)]
        note('other', reads=at + data * (op == 'image_store'), writes=data * (op == 'image_load'), table=sreg(o[2]))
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
        note('other', reads=[vreg(ops[1])], writes=[vreg(ops[0])])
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
                note('other', reads=[ad], writes=list(range(d, d + words * len(offs))))
                return f'LdsRead<{words}, {len(offs)}>(w, {d}, {ad}, {offs[0]}, {offs[-1]});'
            ad = vreg(ops[0]); src = [vreg(x) for x in ops[1:]]
            note('other', reads=[ad] + [x + k for x in src for k in range(words)], writes=[])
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
            note('other', reads=[ad, src], writes=[d] if d >= 0 else [])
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
        note('cmp', src=[lanes_of(ops[1]), lanes_of(ops[2])], to=sreg(ops[0]), rel=m[2], type=m[3], exec=bool(m[1]))
        cmp = f'Cmp(w, {x}, {y}, [](u32 x, u32 y) {{ return {e}; }})'
        if m[1]:
            return f'{{ const u64 r = {cmp}; {set64(sreg(ops[0]), "r")} SetExec(w, r); }}'
        return set64(sreg(ops[0]), cmp)
    m = re.fullmatch(r'v_cmp(x?)_class_f32', base)
    if m:
        raise KeyError(op)
    if base == 'v_cndmask_b32':
        mask = ops[3] if len(ops) > 3 else 'vcc'
        note('select', d=vreg(ops[0]), src=[lanes_of(ops[1]), lanes_of(ops[2])], mask=sreg(mask))
        return f'Select(w, {vreg(ops[0])}, {vsrc(ops[1])}, {vsrc(ops[2])}, {s64(mask)});'
    if base in CARRY:
        ops = ops if len(ops) == 4 else [ops[0], 'vcc'] + ops[1:]
        e, c = CARRY[base]
        note('carry', d=vreg(ops[0]), src=[lanes_of(ops[2]), lanes_of(ops[3])], to=sreg(ops[1]), base=base)
        return set64(sreg(ops[1]), f'OpCarry(w, {vreg(ops[0])}, {vsrc(ops[2])}, {vsrc(ops[3])}, '
                     f'[](u32 x, u32 y) {{ return {e}; }}, [](u32 x, u32 y) {{ return {c}; }})')
    if base == 'v_addc_u32':
        ops = ops if len(ops) == 5 else [ops[0], 'vcc'] + ops[1:]
        note('other', reads=[x for x in (lanes_of(ops[2])[0], lanes_of(ops[3])[0]) if x is not None], writes=[vreg(ops[0])])
        return set64(sreg(ops[1]), f'AddCarry(w, {vreg(ops[0])}, {vsrc(ops[2])}, {vsrc(ops[3])}, {s64(ops[4])})')
    if base == 'v_mad_u64_u32':
        assert ops[4] == '0', ops[4]
        note('other', reads=[x for x in (lanes_of(ops[2])[0], lanes_of(ops[3])[0]) if x is not None], writes=[vreg(ops[0]), vreg(ops[0]) + 1])
        return set64(sreg(ops[1]), f'MulWide(w, {vreg(ops[0])}, {vsrc(ops[2])}, {vsrc(ops[3])})')
    if base == 'v_movreld_b32':
        note('to_indexed', d=vreg(ops[0]), src=[lanes_of(ops[1])])
        return f'Op1(w, ({vreg(ops[0])} + w.s[M0]) & 127, {vsrc(ops[1])}, [](u32 x) {{ return x; }});'
    if base == 'v_movrels_b32':
        note('from_indexed', d=vreg(ops[0]), base=vreg(ops[1]))
        return f'Op1(w, {vreg(ops[0])}, V{{w.v[({vreg(ops[1])} + w.s[M0]) & 127]}}, [](u32 x) {{ return x; }});'
    if base in ('v_readfirstlane_b32', 'v_readlane_b32'):
        note('one', reads=[vreg(ops[1])])
        lane = f'{s32(ops[2])} & 63' if base == 'v_readlane_b32' else 'w.S64(ExecLo) ? std::countr_zero(w.S64(ExecLo)) : 0'
        return set32(sreg(ops[0]), f'w.v[{vreg(ops[1])}][{lane}]')
    if base == 'v_writelane_b32':
        note('one', reads=[])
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
    note('op', d=vreg(ops[0]), src=[lanes_of(x) for x in ops[1:1 + n]], base=base, mods=mods)
    src = ', '.join(vsrc(x) for x in ops[1:1 + n])
    args = ', '.join('u32 ' + c for c in 'xyz'[:n])
    return f'Op{n}(w, {vreg(ops[0])}, {src}, []({args}) {{ return {e}; }});'


program = [] # (kind of the lanes, text, scalars read, scalars written, label, address, name)
for a, size, op, rest in code:
    try:
        t = translate(a, size, op, rest)
    except (KeyError, IndexError, AssertionError, TypeError) as e:
        unknown.setdefault(op, []).append((a, rest, repr(e)))
        t = f'#error {op} {rest}'
        info.clear()
    program.append(dict(info, text=t, op=op, label=labels.get(a), at=a))


def scalars(p):
    """The scalar registers that the text reads and writes; 128 is scc"""
    t = p['text']
    t = t.replace('w.S64(VccLo)', 'w.S64(106)').replace('w.S64(ExecLo)', 'w.S64(126)').replace('w.s[M0]', 'w.s[124]')
    reads, writes = set(), set()
    for m in re.finditer(r'Load(?:Table|Const)<(\d+)>\(w, (\d+)', t):
        writes |= set(range(int(m[2]), int(m[2]) + int(m[1])))
    for m in re.finditer(r'w\.SetS64\((\d+)', t):
        writes |= {int(m[1]), int(m[1]) + 1}
    if 'SetExec' in t:
        writes |= {126, 127}
    for m in re.finditer(r'w\.s\[(\d+)\]( = )?', t):
        (writes if m[2] else reads).add(int(m[1]))
    for m in re.finditer(r'w\.S64\((\d+)\)', t):
        reads |= {int(m[1]), int(m[1]) + 1}
    for m in re.finditer(r'Sharp\{w, (\d+)\}', t):
        reads |= set(range(int(m[1]), int(m[1]) + 4))
    if 'table' in p:
        reads |= set(range(p['table'], p['table'] + 8))
    if re.search(r'w\.scc = ', t):
        writes.add(128)
    if re.search(r'w\.scc(?! = )', t):
        reads.add(128)
    if t.startswith('if (w.scc) {'): # a conditional write leaves the old value
        reads |= writes
    return reads, writes


# How far behind its base an indexed register can be (the shaders' own loops count to 12).
INDEXED = 12
n_code = len(program)
where = {p['label']: i for i, p in enumerate(program) if p['label'] is not None}
for i, p in enumerate(program):
    p['sr'], p['sw'] = scalars(p)
    t = p['text']
    j = re.search(r'goto L(\d+);', t)
    p['next'] = ([where[int(j[1])]] if j else []) + ([i + 1] if i + 1 < n_code and not (j and p['op'] == 's_branch') and p['op'] != 's_endpgm' else [])
    k = p.get('kind')
    src = [x[0] for x in p.get('src', []) if x[0] is not None]
    if k in ('op', 'select', 'carry', 'cmp', 'to_indexed'):
        p['reads'] = src
        p['writes'] = [p['d']] if k in ('op', 'select', 'carry') else []
    if k == 'from_indexed':
        p['reads'], p['writes'] = list(range(p['base'], p['base'] + INDEXED)), [p['d']]
    # what happens to exec: none, less lanes, or anything
    p['exec'] = None
    if 126 in p['sw'] or 127 in p['sw']:
        less = k == 'cmp' or re.search(r'const u64 x = .*, e = w\.S64\(ExecLo\), r = x & ~?e;', t)
        p['exec'] = 'less' if less and '& ~e' not in t else 'any'

# Scalar registers that are still read later on
for p in program:
    p['before'] = (set(), set(), set())
changed = True
while changed:
    changed = False
    for i in range(n_code - 1, -1, -1):
        p = program[i]
        p['slive'] = set().union(*(program[n]['before'][2] for n in p['next']))
        sl = (p['slive'] - p['sw']) | p['sr']
        if sl != p['before'][2]:
            p['before'] = (set(), set(), sl)
            changed = True

# Which vector registers are still read later on. One lane is followed on all its ways through the program,
# together with its own bit of exec and of the masks that exec is made from: masks are only ever put
# together bit by bit, so what one lane does says it all.
MASK = r'(?:w\.S64\((\w+)\)|u64\(s64\((-?\d+)\)\))'


def mask_pair(t):
    return {'VccLo': 106, 'ExecLo': 126}.get(t) or int(t) & ~1


def mask_effect(p):
    """(function from (active, bits) to the possible next ones, the pairs it reads) or None"""
    t = p['text']
    if p.get('kind') in ('cmp', 'carry'):
        return ('test', p['to'] & ~1, bool(p['exec']))
    m = re.fullmatch(rf'(?:w\.SetS64\((\d+), |(SetExec)\(w, ){MASK}\);', t)
    if m:
        return ('copy', 126 if m[2] else int(m[1]) & ~1, mask_pair(m[3]) if m[3] else int(m[4]))if m[3] or m[4] in ('0', '-1') else None
    m = re.fullmatch(rf'\{{ const u64 x = {MASK}, y = {MASK}, r = ([^;]*); w\.scc = r != 0; (?:w\.SetS64\((\d+), r\)|(SetExec)\(w, r\)); \}}', t)
    if m and all(c in (None, '0', '-1') for c in (m[2], m[4])):
        return ('two', 126 if m[7] else int(m[6]) & ~1, mask_pair(m[1]) if m[1] else int(m[2]), mask_pair(m[3]) if m[3] else int(m[4]), m[5])
    m = re.fullmatch(rf'\{{ const u64 x = {MASK}, e = w\.S64\(ExecLo\), r = ([^;]*); w\.scc = r != 0; w\.SetS64\((\d+), e\); SetExec\(w, r\); \}}', t)
    if m and m[2] in (None, '0', '-1'):
        return ('save', int(m[4]) & ~1, mask_pair(m[1]) if m[1] else int(m[2]), m[3])
    return None


for p in program:
    p['effect'] = mask_effect(p)


def next_states(p, on, bits):
    """bits: pair -> the lane's bit in it, where that is known"""
    bit = lambda r: [-r] if r in (0, -1) else [on] if r == 126 else [bits[r]] if r in bits else [0, 1]
    calc = lambda e, x, y: eval(e, {'x': x, 'y': y, 'e': y}) & 1
    e = p['effect']
    if e is None:
        rest = {r: v for r, v in bits.items() if not {r, r + 1} & p['sw']}
        return [(v, rest) for v in ((0, 1) if 126 in p['sw'] or 127 in p['sw'] else (on,))]
    if e[1] not in FOLLOWED:
        return [(on, bits)]
    put = lambda r, v: (v, bits) if r == 126 else (on, {**bits, r: v})
    if e[0] == 'test':
        res = [put(e[1], v) for v in ((0, 1) if on else (0,))]
        return [(b[e[1]], b) for a, b in res] if e[2] else res
    if e[0] == 'copy':
        return [put(e[1], v) for v in bit(e[2])]
    if e[0] == 'two':
        return [put(e[1], v) for v in {calc(e[4], x, y) for x in bit(e[2]) for y in bit(e[3])}]
    return [(v, {**bits, e[1]: on}) for v in {calc(e[3], x, on) for x in bit(e[2])}]


FOLLOWED = {126, 106} # the masks that exec comes from
while True:
    more = {r for p in program if p['effect'] and p['effect'][0] != 'test' and (p['effect'][1] in FOLLOWED or p['effect'][0] == 'save')
            for r in p['effect'][2:4] if isinstance(r, int) and r > 0} - FOLLOWED
    if not more:
        break
    FOLLOWED |= more
print(f'{name}: masks {sorted(FOLLOWED)}', file=sys.stderr)
nodes, succ = {(0, 1, frozenset())}, {}
todo = list(nodes)
while todo:
    i, on, bits = node = todo.pop()
    p = program[i]
    ways = p['next']
    if p['text'] == f'if (w.S64(ExecLo) == 0) goto L' + p['text'].split('goto L')[-1] and on:
        ways = [i + 1]
    if re.match(r'if \(w\.S64\(VccLo\) == 0\)', p['text']) and (106, 1) in bits:
        ways = [i + 1]
    succ[node] = []
    for a, b in next_states(p, on, dict(bits)):
        for n in ways:
            to = (n, a, frozenset((r, v) for r, v in b.items() if r in FOLLOWED and {r, r + 1} & program[n]['before'][2]))
            succ[node].append(to)
            if to not in nodes:
                nodes.add(to); todo.append(to)
                if len(nodes) > 200 * n_code:
                    raise RuntimeError('too many ways')
lanes_before = {n: 0 for n in nodes}
pred = {n: [] for n in nodes}
for n, l in succ.items():
    for t in l:
        pred[t].append(n)
bits_of = lambda regs: sum(1 << r for r in set(regs))
for p in program:
    p['rb'], p['wb'] = bits_of(p.get('reads', [])), bits_of(p.get('writes', []))
todo = sorted(nodes, key=lambda n: n[0]) # taken from the end
queued = set(todo)
while todo:
    n = todo.pop(); queued.discard(n)
    p = program[n[0]]
    live = 0
    for t in succ[n]:
        live |= lanes_before[t]
    if n[1]:
        live = live & ~p['wb'] | p['rb']
    elif p.get('kind') == 'one':
        live |= p['rb']
    if live != lanes_before[n]:
        lanes_before[n] = live
        for q in pred[n]:
            if q not in queued:
                queued.add(q); todo.append(q)
regs_of = lambda x: {r for r in range(128) if x >> r & 1}
sums = [[0, 0, 0] for _ in program] # behind it for the active lanes; before it for active and others
for n in nodes:
    if n[1]:
        for t in succ[n]:
            sums[n[0]][0] |= lanes_before[t]
    sums[n[0]][2 - n[1]] |= lanes_before[n]
for p, (l, a, r) in zip(program, sums):
    p['live'] = regs_of(l)
    p['before'] = (regs_of(a), regs_of(r), p['before'][2])
print(f'{name}: {len(nodes)} ways of a lane through {n_code} instructions', file=sys.stderr)

# Operations on four lanes; x, y, z are words, xf and so on the same as numbers
fused_ops = {
    'v_mov_b32': 'x', 'v_add_f32': 'AsU(xf + yf)', 'v_sub_f32': 'AsU(xf - yf)', 'v_subrev_f32': 'AsU(yf - xf)',
    'v_mul_f32': 'AsU(xf * yf)', 'v_min_f32': 'AsU(MinF(xf, yf))', 'v_max_f32': 'AsU(MaxF(xf, yf))',
    'v_rcp_f32': 'AsU(Rcp4(xf))', 'v_rcp_iflag_f32': 'AsU(Rcp4(xf))', 'v_rsq_f32': 'AsU(Rsq4(xf))',
    'v_rcp_legacy_f32': 'AsU(Rcp4(xf)) & ~AsU(xf == 0.0f)',
    'v_sqrt_f32': 'AsU(__builtin_elementwise_sqrt(xf))', 'v_trunc_f32': 'AsU(__builtin_elementwise_trunc(xf))',
    'v_floor_f32': 'AsU(__builtin_elementwise_floor(xf))', 'v_ceil_f32': 'AsU(__builtin_elementwise_ceil(xf))',
    'v_log_f32': 'AsU(__builtin_elementwise_log2(xf))', 'v_exp_f32': 'AsU(__builtin_elementwise_exp2(xf))',
    'v_cvt_f32_u32': 'AsU(__builtin_convertvector(x, F4))', 'v_cvt_f32_i32': 'AsU(__builtin_convertvector(AsS(x), F4))',
    'v_cvt_u32_f32': 'ToUint4(xf)', 'v_and_b32': 'x & y', 'v_or_b32': 'x | y', 'v_xor_b32': 'x ^ y', 'v_not_b32': '~x',
    'v_lshl_b32': 'x << (y & 31)', 'v_lshlrev_b32': 'y << (x & 31)', 'v_lshr_b32': 'x >> (y & 31)', 'v_lshrrev_b32': 'y >> (x & 31)',
    'v_mul_lo_i32': 'x * y', 'v_mul_lo_u32': 'x * y', 'v_bfi_b32': 'Blend(x, y, z)',
    'v_min_u32': '__builtin_elementwise_min(x, y)', 'v_max_u32': '__builtin_elementwise_max(x, y)',
    'v_bcnt_u32_b32': '__builtin_elementwise_popcount(x) + y',
    'v_sad_u32': '__builtin_elementwise_max(x, y) - __builtin_elementwise_min(x, y) + z',
}
for k in ('v_mad_f32', 'v_mac_f32', 'v_madak_f32', 'v_madmk_f32', 'v_fma_f32'):
    fused_ops[k] = 'AsU(xf * yf + zf)' if k != 'v_fma_f32' else 'AsU(__builtin_elementwise_fma(xf, yf, zf))'
FUSED_CARRY = {'v_add_i32': ('x + y', 'x + y < x'), 'v_sub_i32': ('x - y', 'x < y'), 'v_subrev_i32': ('y - x', 'y < x')}
FUSED_CARRY.update({k.replace('i32', 'u32'): v for k, v in list(FUSED_CARRY.items())})
REL_4 = {'lt': '<', 'eq': '==', 'le': '<=', 'gt': '>', 'ge': '>=', 'ne': '!=', 'lg': '!='}
REL_4F = {'lt': 'xf < yf', 'eq': 'xf == yf', 'le': 'xf <= yf', 'gt': 'xf > yf', 'ge': 'xf >= yf', 'neq': 'xf != yf'}
NOT_4F = {'nge': 'xf >= yf', 'ngt': 'xf > yf', 'nle': 'xf <= yf', 'nlt': 'xf < yf'}


def can_fuse(p):
    k = p.get('kind')
    if k == 'op':
        return p['base'] in fused_ops and set(p['mods']) <= {'clamp'}
    if k == 'cmp':
        return not p['exec'] and (p['type'] != 'f32' and p['rel'] in REL_4 or p['type'] == 'f32' and (p['rel'] in REL_4F or p['rel'] in NOT_4F or p['rel'] == 'u'))
    if k == 'carry':
        return p['base'] in FUSED_CARRY
    if k in ('load', 'store'):
        return p['plain']
    return k in ('select', 'to_indexed', 'from_indexed')


class Loop:
    """Operations that follow each other, as one loop over the lanes. The scalar instructions between them
    all run before it: what a vector operation reads of theirs is kept aside at its place."""
    def __init__(self):
        self.before, self.body, self.items = [], [], []
        self.now, self.dirty = {}, {}      # vector register -> its value's name; the ones to write back
        self.masks = {}                    # scalar register -> name of the mask made in here
        self.asides, self.version = {}, {} # what has been kept aside already
        self.count = 0
        self.store = None                  # (sharp, index) of the stores
        self.loads = False
        self.beside = {}                   # name -> (another name, how many words behind it)
        self.singles = {}                  # (buffer, name) -> {words behind it: lines}

    def fresh(self, prefix):
        self.count += 1
        return f'{prefix}{self.count}'

    def aside(self, kind, text, regs):
        """The name of a scalar thing's value at this place"""
        key = (text, tuple(self.version.get(r, 0) for r in regs))
        if key not in self.asides:
            self.asides[key] = self.fresh({'u32': 'c', 'u64': 'k', 'Buffer': 'b', 'U4': 's'}[kind])
            self.before.append(f'const {kind} {self.asides[key]}{{{text}}};')
        return self.asides[key]

    def let(self, value, kind='U4', prefix='x'):
        name = self.fresh(prefix)
        self.body.append(f'const {kind} {name} = {value};')
        return name

    def get(self, r):
        if r not in self.now:
            self.now[r] = self.let(f'Get(w.v[{r}], i)')
        return self.now[r]

    def near(self, src, name, words):
        if src[0] is not None and words < 12 and not src[2] and not src[3]:
            self.beside[name] = (self.now_before[src[0]], words)

    def put(self, r, name):
        self.now[r] = self.dirty[r] = name

    def source(self, s):
        r, text, ab, neg = s
        if r is not None:
            e = self.get(r)
        else:
            regs = [int(x) for x in re.findall(r'w\.s\[(\d+)\]', text)]
            regs += [128] * ('scc' in text) + [106, 107] * ('VccLo' in text) + [126, 127] * ('ExecLo' in text)
            e = self.aside('U4', f'Dup({text})', regs)
        e = f'({e} & 0x7fffffffu)' if ab else e
        return f'({e} ^ 0x80000000u)' if neg else e

    def flush(self, regs):
        for r in sorted(self.dirty):
            if r in regs:
                self.body.append(f'Keep(w.v[{r}], i, m, {self.dirty[r]});')
        self.dirty = {r: n for r, n in self.dirty.items() if r not in regs}

    def fill(self, e, p):
        names = [self.source(s) for s in p['src']]
        e = re.sub(r'\b([xyz])f\b', r'AsF(\1)', e)
        return re.sub(r'\b([xyz])\b', lambda m: names['xyz'.index(m[1])], e)

    def refuses(self, p):
        """True: the loop has to end before this instruction"""
        k = p.get('kind')
        pending = {x for r in self.masks for x in (r, r + 1)}
        if k is None: # a scalar one
            if p['sr'] & pending or p['exec'] or p['next'] != [p['i'] + 1]:
                return True
            if (p['sw'] & pending) and any(not {r, r + 1} <= p['sw'] for r in self.masks if {r, r + 1} & p['sw']):
                return True
            return bool(self.store) and p['text'].startswith('Load')
        reads = set(p['sr'])
        if k == 'select' and p['mask'] in self.masks:
            reads -= {p['mask'], p['mask'] + 1}
        if reads & pending:
            return True
        if k in ('cmp', 'carry') and any(r != p['to'] and {r, r + 1} & {p['to'], p['to'] + 1} for r in self.masks):
            return True
        if k == 'load':
            return self.store is not None
        if k == 'store' and p['i'] in APART:
            return False
        if k == 'store':
            return self.loads or self.store not in (None, (self.sharp(p), self.now.get(p['ad'])))
        return False

    def sharp(self, p):
        return (p['r'], tuple(self.version.get(p['r'] + k, 0) for k in range(4)))

    def add(self, p):
        self.items.append(p)
        for r in p.get('reads', []) if p.get('kind') in ('op', 'carry') else []:
            self.get(r)
        self.now_before = dict(self.now)
        k = p.get('kind')
        if k is None:
            if p['text']:
                self.before.append(p['text'])
            for r in p['sw']:
                self.version[r] = self.version.get(r, 0) + 1
                self.masks.pop(r, None)
        elif k == 'op':
            e = fused_ops[p['base']]
            if 'clamp' in p['mods']:
                e = f'AsU(MinF(MaxF({e[4:-1]}, F4(0.0f)), F4(1.0f)))'
            v = self.fill(e, p)
            v = v if re.fullmatch(r'\w+', v) else self.let(v)
            self.put(p['d'], v)
            c = [x[1] if x[0] is None and re.fullmatch(r'0x\w+u', x[1] or '') else None for x in p['src']]
            if p['base'] == 'v_bcnt_u32_b32' and c[0]:
                self.near(p['src'][1], v, bin(int(c[0][:-1], 0)).count('1'))
            if p['base'] == 'v_sad_u32' and c[0] and c[1]:
                self.near(p['src'][2], v, abs(int(c[0][:-1], 0) - int(c[1][:-1], 0)))
        elif k == 'cmp':
            if p['type'] != 'f32':
                T = 'AsS' if p['type'] == 'i32' else ''
                v = self.fill(f'AsU({T}(x) {REL_4[p["rel"]]} {T}(y)) & m', p)
            elif p['rel'] == 'u':
                v = self.fill('AsU((xf != xf) | (yf != yf)) & m', p)
            elif p['rel'] in NOT_4F:
                v = self.fill(f'~AsU({NOT_4F[p["rel"]]}) & m', p)
            else:
                v = self.fill(f'AsU({REL_4F[p["rel"]]}) & m', p)
            self.masks[p['to']] = self.let(v, prefix='q')
        elif k == 'carry':
            e, c = FUSED_CARRY[p['base']]
            v, q = self.fill(e, p), self.fill(f'AsU({c}) & m', p)
            v = self.let(v)
            if e == 'x + y' and p['src'][0][0] is None and re.fullmatch(r'0x\w+u', p['src'][0][1]):
                self.near(p['src'][1], v, int(p['src'][0][1][:-1], 0))
            self.masks[p['to']] = self.let(q, prefix='q')
            self.put(p['d'], v)
        elif k == 'select':
            if p['mask'] in self.masks:
                q = self.masks[p['mask']]
            else:
                q = self.let(f'MaskOf({self.aside("u64", f"w.S64({p["mask"]})", [p["mask"], p["mask"] + 1])}, i)', prefix='q')
            self.put(p['d'], self.let(self.fill(f'Blend({q}, y, x)', p)))
        elif k in ('load', 'store'):
            regs = list(range(p['r'], p['r'] + 4)) + [int(x) for x in re.findall(r'w\.s\[(\d+)\]', p['so'])]
            b = self.aside('Buffer', f'Sharp{{w, {p["r"]}}}, {p["so"]}, {p["off"]}', regs)
            at = self.get(p['ad'])
            if k == 'load':
                self.loads = True
                q = self.let(f'LoadQuad<{p["n"]}>({b}, {at}, m)', kind='auto', prefix='e')
                if p['n'] == 1 and type(self) is Loop:
                    x, k = self.beside.get(at, (at, 0))
                    self.singles.setdefault((b, x), {}).setdefault(k, []).append((len(self.body) - 1, q))
                for j in range(p['n']):
                    self.put(p['d'] + j, f'{q}.v[{j}]')
            else:
                x = ', '.join(self.get(p['d'] + j) for j in range(p['n']))
                self.store = (self.sharp(p), at)
                self.body.append(f'StoreQuad<{p["n"]}>({b}, {at}, m, {{{{{x}}}}});')
        elif k == 'from_indexed':
            c = self.aside('u32', 'w.s[M0]', [124])
            self.flush(range(p['base'], p['base'] + INDEXED))
            self.put(p['d'], self.let(f'Get(w.v[({p["base"]} + {c}) & 127], i)'))
        elif k == 'to_indexed':
            c = self.aside('u32', 'w.s[M0]', [124])
            x = self.source(p['src'][0])
            span = range(p['d'], p['d'] + INDEXED)
            self.flush(span)
            self.body.append(f'Keep(w.v[({p["d"]} + {c}) & 127], i, m, {x});')
            self.now = {r: n for r, n in self.now.items() if r not in span}

    def end(self):
        """The lines of the loop, or the plain ones when it is not worth it"""
        global num_fused, num_loops
        vector = [p for p in self.items if p.get('kind')]
        if len(vector) < 2 and not any(p['kind'] in ('load', 'store') for p in vector):
            return [p['text'] for p in self.items if p['text']]
        num_fused += len(vector); num_loops += 1
        for (b, x), words in self.singles.items():
            if len(words) >= 6:
                lines = sorted((n, q, k) for k, l in words.items() for n, q in l)
                g = self.fresh('g')
                for n, q, k in lines:
                    assert self.body[n].startswith(f'const auto {q} = LoadQuad<1>')
                    self.body[n] = f'const Quad<1> {q}{{{{{g}.v[{k}]}}}};'
                self.body[lines[0][0]] = f'const auto {g} = LoadRow({b}, {x}, m);\n                ' + self.body[lines[0][0]]
        last = self.items[-1]
        self.dirty = {r: n for r, n in self.dirty.items() if r in last['live']}
        self.flush(set(self.dirty))
        kept = {r: n for r, n in self.masks.items() if {r, r + 1} & last['slive']}
        for r, n in kept.items():
            self.before.append(f'u64 out{r} = 0;')
            self.body.append(f'out{r} |= BitsOf({n}, i);')
        return (['{'] + ['    ' + x for x in self.before] + ['    GCN_QUADS(w) {', '        const U4 m = Get(w.m, i);']
                + ['        ' + x for x in self.body] + ['    }'] + [f'    w.SetS64({r}, out{r});' for r in kept] + ['}'])


class Cycle(Loop):
    """The shader's own loop whose lanes drop out one by one, turned inside out: four lanes go all the way
    round before the next four begin. Nothing in it writes memory, so the order between lanes is free."""
    class No(Exception):
        pass

    def __init__(self, items, leave):
        super().__init__()
        self.early, self.fixed = [], set()
        *items, self.test = items
        order = items + [self.test]
        to = self.test['to']
        written = set().union(*(p['sw'] for p in order))
        after = program[leave]['before']
        if (written & after[2]) - {126, 127, to, to + 1}:
            raise self.No(f'scalars {written & after[2]} are read behind it')
        seen, turning = set(), set() # what comes in from the time before
        for p in order:
            turning |= {r for r in p['sr'] if r in written and r not in seen}
            seen |= p['sw']
        self.turning, self.old = turning, set()
        self.lanes_written = {r for p in order for r in p.get('writes', [])}
        seen, self.carried = set(), set()
        for p in order:
            self.carried |= {r for r in p.get('reads', []) if r in self.lanes_written and r not in seen}
            seen |= set(p.get('writes', []))
        self.needed = self.lanes_written & (after[0] | after[1])
        for p in items:
            k = p.get('kind')
            if k is None:
                self.scalar(p)
                continue
            if not can_fuse(p) or k in ('store', 'to_indexed', 'from_indexed'):
                raise self.No(p['text'])
            if k == 'select' and p['mask'] not in self.masks and {p['mask'], p['mask'] + 1} & self.turning:
                raise self.No(p['text'])
            if k == 'load' and set(p['sr']) & self.turning:
                raise self.No(p['text'])
            if {x for r in self.masks for x in (r, r + 1)} & (p['sr'] - ({p['mask'], p['mask'] + 1} if k == 'select' else set())):
                raise self.No(p['text'])
            self.add(p)
        self.add(dict(self.test, exec=None))

    def scalar(self, p):
        t = p['text']
        self.masks = {r: n for r, n in self.masks.items() if not {r, r + 1} & p['sw']}
        if not t:
            return
        if not p['sr'] & self.turning:
            self.before.append(t)
            for r in p['sw']:
                self.version[r] = self.version.get(r, 0) + 1
            self.turning -= p['sw']
            return
        if 'Load' in t or 'S64' in t:
            raise self.No(t)
        def word(m):
            r = 128 if m[0].startswith('w.scc') else 124 if m[1] == 'M0' else int(m[1])
            if m[2]:
                self.turning.add(r); self.old.add(r)
                return f'n{r}{m[2]}'
            if r in self.turning:
                self.old.add(r)
                return f'n{r}'
            return self.aside('u32', 'w.scc' if r == 128 else f'w.s[{r}]', [r])
        keep = set(self.turning)
        parts = re.sub(r'w\.(?:scc()|s\[(\w+)\])( = )?', lambda m: word([m[0], m[2], m[3]]), t)
        self.body.append(parts)

    def let(self, value, kind='U4', prefix='x'):
        name = self.fresh(prefix)
        parts = set(re.findall(r'\b[a-z]\d+\b', value))
        fixed = parts <= self.fixed | set(self.asides.values()) and not re.search(r'& m\b', value)
        (self.early if fixed else self.body).append(f'const {kind} {name} = {value};')
        if fixed:
            self.fixed.add(name)
        return name

    def get(self, r):
        if r not in self.now:
            self.now[r] = self.let(f'r{r}' if r in self.lanes_written else f'Get(w.v[{r}], i)')
        return self.now[r]

    def source(self, s):
        r, text, ab, neg = s
        regs = [int(x) for x in re.findall(r'w\.s\[(\d+)\]', text)] if r is None else []
        if any(x in self.turning for x in regs):
            assert len(regs) == 1 and not ab and not neg, text
            self.old.add(regs[0])
            return self.let(f'Dup(n{regs[0]})')
        return super().source(s)

    def end(self):
        global num_fused, num_loops
        num_fused += sum(1 for p in self.items if p.get('kind')); num_loops += 1
        to = self.test['to']
        names = sorted(self.carried | self.needed)
        out = ['{'] + ['    ' + x for x in [f'const u32 old{r} = {"w.scc" if r == 128 else f"w.s[{r}]"};' for r in sorted(self.old)] + self.before]
        out += ['    GCN_QUADS(w) {', '        U4 m = Get(w.m, i);']
        out += [f'        u32 n{r} = old{r};' for r in sorted(self.old)]
        out += [f'        U4 r{r} = Get(w.v[{r}], i);' for r in names]
        out += ['        ' + x for x in self.early] + ['        do {'] + ['            ' + x for x in self.body]
        for r in names:
            if r in self.dirty:
                out.append(f'            r{r} = {f"Blend(m, {self.dirty[r]}, r{r})" if r in self.needed else self.dirty[r]};')
        out += [f'            m = {self.masks[to]};', '        } while (Any(m));']
        out += [f'        std::memcpy(w.v[{r}] + i, &r{r}, 16);' for r in sorted(self.needed)]
        return out + ['    }', f'    w.SetS64({to}, 0);', '    SetExec(w, 0);', '}']


class Steps(Loop):
    """A loop of the shader that all lanes go round together, each moving nothing but its own element of one
    buffer. What is the same for all lanes is worked out for several rounds ahead; then four lanes go through
    these rounds with their element in a register."""
    class No(Exception):
        pass

    def __init__(self, first, items, leave):
        super().__init__()
        *items, store = items
        if store.get('kind') != 'store' or any(p.get('kind') in ('store', 'to_indexed', 'from_indexed', 'cmp', 'carry', 'select') or p.get('kind') and not can_fuse(p) for p in items):
            raise self.No('kinds')
        self.stored, self.first = store, first
        order = first + items + [store]
        written = set().union(*(p['sw'] for p in order))
        if 126 in written or 127 in written:
            raise self.No('exec')
        seen, self.turning = set(), set()
        for p in order:
            self.turning |= {r for r in p['sr'] if r in written and r not in seen}
            seen |= p['sw']
        self.lanes_written = {r for p in order for r in p.get('writes', [])}
        seen, self.carried = set(), set()
        for p in order:
            self.carried |= {r for r in p.get('reads', []) if r in self.lanes_written and r not in seen}
            seen |= set(p.get('writes', []))
        after = program[leave]['before']
        self.needed = self.lanes_written & (after[0] | after[1])
        self.own = store['ad']
        if self.own in self.lanes_written or any(p['ad'] != self.own for p in items if p.get('kind') == 'load'):
            raise self.No('elements of others')
        self.each, self.kept, self.kinds = [], [], {} # name -> 'all' (rounds), 'step', 'lane' or 'both'
        self.moved = None
        for p in first + items:
            self.version_of = None
            if p.get('kind') is None:
                if p['text']:
                    self.each.append(p['text'])
                turns = bool(p['sr'] & self.turning)
                self.turning = self.turning | p['sw'] if turns else self.turning - p['sw']
                for r in p['sw']:
                    self.version[r] = self.version.get(r, 0) + 1
                continue
            if p.get('kind') == 'load' and set(p['sr']) & self.turning:
                raise self.No('another buffer each time')
            if p.get('kind') == 'load' and (self.sharp(p), p['so'], p['off'], p['n']) == self.target():
                if self.moved is not None:
                    raise self.No('read twice')
                self.moved = [self.fresh('p') for _ in range(p['n'])]
                self.items.append(p)
                for j, n in enumerate(self.moved):
                    self.kinds[n] = 'both'
                    self.put(p['d'] + j, n)
                continue
            self.add(p)
        if self.moved is None or set(store['sr']) & self.turning or (self.sharp(store), store['so'], store['off'], store['n']) != self.target():
            raise self.No('another element')
        self.items.append(store)
        self.result = [self.get(store['d'] + j) for j in range(store['n'])]
        self.buffer = self.aside('Buffer', f'Sharp{{w, {store["r"]}}}, {store["so"]}, {store["off"]}', list(range(store['r'], store['r'] + 4)))

    def target(self):
        """The stored element as a load would name it: the table is read once more in every round, so the text counts"""
        s = self.stored
        return (self.sharp(s), s['so'], s['off'], s['n'])

    def sharp(self, p):
        i = p['i'] # the instruction that wrote the buffer's description
        while not program[i]['sw'] & set(range(p['r'], p['r'] + 4)):
            i -= 1
        return (p['r'], program[i]['text'], i)

    def aside(self, kind, text, regs):
        key = (text, tuple(self.version.get(r, 0) for r in regs))
        if key not in self.asides:
            n = self.asides[key] = self.fresh({'u32': 'c', 'u64': 'k', 'Buffer': 'b', 'U4': 's'}[kind])
            step = bool(set(regs) & self.turning)
            self.kinds[n] = 'step' if step else 'all'
            (self.kept if step else self.before).append((kind, n))
            self.each.append(f'{n} = {kind}{{{text}}};')
        return self.asides[key]

    def let(self, value, kind='U4', prefix='x'):
        name = self.fresh(prefix)
        parts = {self.kinds[x] for x in re.findall(r'\b[a-z]\d+\b', value)}
        if re.search(r'& m\b', value):
            raise self.No(value)
        lane = 'both' in parts or 'lane' in parts and 'step' in parts or bool(re.search(r'\bi\)|, m\)', value)) and 'step' in parts
        if lane:
            self.kinds[name] = 'both'
            self.body.append(f'const {kind} {name} = {value};')
        elif 'lane' in parts or re.search(r'\bi\)|, m\)', value):
            self.kinds[name] = 'lane'
            self.early.append(f'const {kind} {name} = {value};')
        else:
            self.kinds[name] = 'step' if 'step' in parts else 'all'
            (self.kept if 'step' in parts else self.before).append((kind, name))
            self.each.append(f'{name} = {value};')
        return name

    early = None

    def get(self, r):
        if self.early is None:
            self.early = []
        if r not in self.now:
            if r in self.lanes_written:
                self.kinds[f'r{r}'] = 'both'
                self.now[r] = self.let(f'r{r}')
            else:
                self.now[r] = self.let(f'Get(w.v[{r}], i)')
        return self.now[r]

    def end(self):
        global num_fused, num_loops
        num_fused += sum(1 for p in self.items if p.get('kind')); num_loops += 1
        names = sorted(self.carried | self.needed)
        body = list(self.body)
        for r in names:
            if r in self.dirty:
                body.append(f'r{r} = {self.dirty[r]};')
        body += [f'{a} = next{j};' for j, a in enumerate(self.moved)]
        at = body.index(f'{self.moved[0]} = next0;')
        body[at:at] = [f'const U4 next{j} = {n};' for j, n in enumerate(self.result)]
        # the results of this round before anything is written over
        text = '\n'.join(body + [f'{n}' for n in self.result])
        used = [(k, n) for k, n in self.kept if re.search(rf'\b{n}\b', text)]
        for k, n in used:
            body = [re.sub(rf'\b{n}\b', f't.{n}', x) for x in body]
        fill = [re.sub(r'^([a-z]\d+) = ', lambda m: f'const auto {m[1]} = ' if m[1] in {n for _, n in self.kept} else m[0], x) for x in self.each]
        test = [p['text'] for p in self.first if p['text']]
        fill = fill[len(test):] # the test before the first round has just been made
        out = ['{', '    struct Step {'] + [f'        {k} {n};' for k, n in used] + ['    };', f'    Step steps[{STEPS}];']
        out += [f'    {k} {n};' for k, n in self.before] + ['    do {', '        u32 rounds = 0;', '        do {']
        out += ['            ' + x for x in fill] + [f'            steps[rounds++] = {{{", ".join(n for _, n in used)}}};']
        apart = ' && '.join(f'IsApart({self.buffer}, {n})' for k, n in self.before if k == 'Buffer' and n != self.buffer)
        out += ['            ' + x for x in test] + [f'        }} while (w.scc && rounds < {f"({apart} ? {STEPS} : 1)" if apart else STEPS});', '        GCN_QUADS(w) {', '            const U4 m = Get(w.m, i);']
        out += [f'            U4 r{r} = Get(w.v[{r}], i);' for r in names]
        own = self.get(self.own)
        out += ['            ' + x for x in self.early]
        out += [f'            auto [{", ".join(self.moved)}] = LoadQuad<{len(self.moved)}>({self.buffer}, {own}, m).v;']
        out += ['            for (u32 n = 0; n < rounds; ++n) {', '                const Step& t = steps[n];'] + ['                ' + x for x in body] + ['            }']
        out += [f'            StoreQuad<{len(self.moved)}>({self.buffer}, {own}, m, {{{{{", ".join(self.moved)}}}}});']
        out += [f'            Keep(w.v[{r}], i, m, r{r});' for r in names]
        return out + ['        }', '    } while (w.scc);', '}']


STEPS = 16


def steps_at(i):
    """(the index of the way out, a Steps, the end) of such a loop that begins here"""
    k = i
    while k < n_code and (k == i or program[k]['label'] is None) and program[k].get('kind') is None and program[k]['next'] == [k + 1] and not program[k]['exec']:
        k += 1
    m = re.fullmatch(r'if \(!w\.scc\) goto L(\d+);', program[k]['text'])
    e = k + 1
    while m and e < n_code and program[e]['label'] is None and program[e]['next'] == [e + 1] and not program[e]['exec'] and program[e]['op'] != 's_barrier':
        e += 1
    if not m or e >= n_code or program[e]['label'] is not None or program[e]['text'] != f'goto L{program[i]["label"]};':
        return None
    items = [p for p in program[k + 1:e]]
    while items and not items[-1]['text']:
        items.pop()
    try:
        return k, Steps(program[i:k], items, where[int(m[1])]), e
    except Steps.No as x:
        print(f'{name}: L{program[i]["label"]} does not go by steps: {x}', file=sys.stderr)
        return None


def cycle_at(i):
    """(the index of the loop's test, a Cycle, the end) of a loop that begins here and can be turned"""
    k = i
    while k < n_code and (k == i or program[k]['label'] is None) and program[k].get('kind') in (None, 'op', 'carry') and program[k]['next'] == [k + 1] and not program[k]['exec']:
        k += 1
    if k + 1 >= n_code or program[k].get('kind') != 'cmp' or program[k]['exec'] != 'less' or k > i and program[k]['label'] is not None:
        return None
    m = re.fullmatch(r'if \(w\.S64\(ExecLo\) == 0\) goto L(\d+);', program[k + 1]['text'])
    e = k + 2
    while m and e < n_code and program[e]['label'] is None and program[e]['next'] == [e + 1] and not program[e]['exec']:
        e += 1
    if not m or e >= n_code or program[e]['label'] is not None or program[e]['text'] != f'goto L{program[i]["label"]};':
        return None
    test = dict(program[k], exec=None)
    if not can_fuse(test):
        return None
    for p in program[i:e + 1]:
        if p.get('kind') and p is not program[k] and not can_fuse(p):
            return None
    try:
        return k, Cycle(program[k + 2:e] + program[i:k] + [program[k]], where[int(m[1])]), e
    except Cycle.No as x:
        print(f'{name}: L{program[i]["label"]} is not turned: {x}', file=sys.stderr)
        return None


# Loops that fetch the points of a constraint, move them and put them back: the shader deals the constraints
# out so that no two lanes share a point, or it would lose moves itself. So a lane need not wait for the others.
APART = set()
for i, p in enumerate(program):
    j = re.fullmatch(r'goto L(\d+);', p['text'])
    if j and where[int(j[1])] < i:
        body = range(where[int(j[1])], i)
        kinds = [program[x].get('kind') for x in body]
        plain = all(program[x]['label'] is None for x in body[1:]) and 'other' not in kinds
        if plain and kinds.count('store') >= 3 and 'load' not in kinds[kinds.index('store'):]:
            APART |= set(body)
if len(sys.argv) > 3 and sys.argv[3] == 'strict':
    APART = set()
num_fused = num_loops = num_turned = 0
num_lanes = sum(1 for p in program if p.get('kind'))
loop = Loop()
turned = {}
skip = -1
for i, p in enumerate(program):
    p['i'] = i
for i, p in enumerate(program):
    if i <= skip:
        continue
    if p['label'] is not None and (c := cycle_at(i)):
        turned[c[0] + 1] = c
    if p['label'] is not None and (c := steps_at(i)):
        turned[c[0]] = c
    if i in turned: # the test that comes first has just been written: only the lanes that go in are left
        test, c, skip = turned[i]
        out += ['    ' + x for x in loop.end()]
        loop = Loop()
        num_turned += 1
        out.append('    ' + p['text'])
        out += ['    ' + x for x in c.end()]
        continue
    fits = can_fuse(p) if p.get('kind') else p['next'] == [i + 1] and not p['exec'] and p['op'] != 's_barrier' and not p['text'].startswith('#')
    if p['label'] is not None or not fits or loop.refuses(p):
        out += ['    ' + x for x in loop.end()]
        loop = Loop()
    if p['label'] is not None:
        out.append(f'L{p["label"]}:;')
    if fits and loop.refuses(p): # an empty loop takes everything that fits
        raise RuntimeError(p['text'])
    if fits:
        loop.add(p)
    elif p['text']:
        out.append('    ' + p['text'])
out += ['    ' + x for x in loop.end()]
if len(sys.argv) == 4 and sys.argv[3] == 'loops':
    for i, p in enumerate(program):
        j = re.search(r'goto L(\d+);', p['text'])
        if j and where[int(j[1])] <= i:
            a = where[int(j[1])]
            seq = []
            for q in program[a:i + 1]:
                k = q.get('kind')
                c = ('X' if q['exec'] else {'load': 'l', 'store': 'S', 'op': '.', 'carry': '.', 'select': '.', 'cmp': 'c', 'other': 'D', 'one': '1', 'from_indexed': 'i', 'to_indexed': 'I'}[k]) if k else ('X' if q['exec'] else 'g' if 'goto' in q['text'] else 'B' if q['op'] == 's_barrier' else 't' if q['text'].startswith('Load') else 's' if q['text'] else '')
                if q['label'] is not None:
                    c = '|' + c
                seq.append(c)
            print(f"L{j[1]} {a}-{i}", ''.join(seq)[:230], file=sys.stderr)
functors = {}
def functor(m):
    k = (m[1], m[2])
    if k not in functors:
        functors[k] = f'{name}_f{len(functors)}'
    return functors[k] + '{}'
out = [re.sub(r'\[\]\(([^)]*)\) \{ return (.*?); \}(?=[,)])', functor, l) for l in out]
if True:
    print('// SPDX-FileCopyrightText: Copyright 2026 shadPS4 Emulator Project\n// SPDX-License-Identifier: GPL-2.0-or-later\n')
    print('#include "video_core/cpu_shaders/gcn_wave.h"\n\nnamespace Gcn {\n')
for (args, e), fn in functors.items():
    kind = 'bool' if re.search(r'^(true|false)$|[<>]=? |[!=]= |^!', e) and '?' not in e and not e.startswith('B(') and '<<' not in e and '>>' not in e and 'u32(' not in e[:4] else 'u32'
    print(f'struct {fn} {{\n    GCN_INLINE {kind} operator()({args}) const {{ return {e}; }}\n}};')
print(f'// {name}: from {len(code)} instructions by gcn2cpp.py, {num_fused} of {num_lanes} vector operations in {num_loops} loops, {num_turned} turned')
print(f'void {name}(Wave& w) {{')
print('    switch (w.pc) {')
for i in range(1, barriers + 1):
    print(f'    case {i}: goto B{i};')
print('    default: break;\n    }')
print('\n'.join(out))
print('}')
if True:
    print('\n} // namespace Gcn')
print(f'// registers: {max_v + 1} vector, {barriers} barriers')
for op, l in unknown.items():
    print(f'unknown {op} x{len(l)}: {l[0]}', file=sys.stderr)
print(f'{name}: {len(code)} instructions, {barriers} barriers, {max_v + 1} vector registers, {len(unknown)} unknown kinds', file=sys.stderr)
