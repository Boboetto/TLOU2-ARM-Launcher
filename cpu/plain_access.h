// SPDX-License-Identifier: GPL-2.0-or-later
// Translated game code reads and writes with acquire and release order, as x86 does. ARM cores do that
// for unaligned addresses only within 16 bytes (FEAT_LSE2); beyond, the instruction raises SIGBUS.
// Data like that is never used to pass work between threads: the same access without an order takes its place.
#pragma once
#include <cstdint>

// The plain load or store for an ordered one, 0 for any other instruction.
constexpr uint32_t PlainAccess(uint32_t code) {
    // LDAPUR*, STLUR*: size:011001:opc:0:imm9:00:Rn:Rt -> LDUR*, STUR* size:111000:opc:0:imm9:00:Rn:Rt
    if ((code & 0x3f200c00) == 0x19000000) {
        return (code & ~0x3f000000u) | 0x38000000;
    }
    const uint32_t size_and_registers = code & 0xc00003ff;
    // LDAPR, LDAR -> LDR [Rn]
    if ((code & 0x3ffffc00) == 0x38bfc000 || (code & 0x3ffffc00) == 0x08dffc00) {
        return size_and_registers | 0x39400000;
    }
    // STLR -> STR [Rn]
    if ((code & 0x3ffffc00) == 0x089ffc00) {
        return size_and_registers | 0x39000000;
    }
    return 0;
}
