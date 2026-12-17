#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""List files in a Sony PSARC archive (reads the manifest, entry 0)."""
import lzma, struct, sys, zlib

def read_entries(path):
    with open(path, 'rb') as f:
        hdr = f.read(32)
        magic, vmaj, vmin, comp, toc_len, ent_size, n_ent, block, flags = struct.unpack('>4sHH4sIIIII', hdr)
        assert magic == b'PSAR', 'not a PSARC'
        toc = f.read(toc_len - 32)
        entries = []
        for i in range(n_ent):
            e = toc[i * ent_size:(i + 1) * ent_size]
            idx = struct.unpack('>I', e[16:20])[0]
            size = int.from_bytes(e[20:25], 'big')
            off = int.from_bytes(e[25:30], 'big')
            entries.append((idx, size, off))
        bw = 2 if block <= 0x10000 else 3 if block <= 0x1000000 else 4
        tbl = toc[n_ent * ent_size:]
        sizes = [int.from_bytes(tbl[i:i + bw], 'big') for i in range(0, len(tbl) - bw + 1, bw)]

        def extract(entry):
            idx, size, off = entry
            out = bytearray(); f.seek(off)
            while len(out) < size:
                z = sizes[idx]; idx += 1
                chunk = f.read(z if z else block)
                if z and z != min(block, size - len(out)):
                    try:
                        chunk = zlib.decompress(chunk) if comp == b'zlib' else lzma.decompress(chunk)
                    except Exception:
                        pass
                out += chunk
            return bytes(out[:size])

        names = extract(entries[0]).decode('utf-8', 'replace').replace('\x00', '\n').replace(' ', '\n').split()
        return [(n, e[1]) for n, e in zip(names, entries[1:])], comp, flags

if __name__ == '__main__':
    files, comp, flags = read_entries(sys.argv[1])
    print(f'# compression={comp.decode()} flags={flags:#x} files={len(files)}')
    for n, s in files:
        print(s, n)
