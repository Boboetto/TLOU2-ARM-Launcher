#ifndef CORE_RECOMPILER_INCLUDE_RX_X87_HPP
#define CORE_RECOMPILER_INCLUDE_RX_X87_HPP

// The x87 stack in software. Registers stay in the 80-bit format in the context; the arithmetic is done with 113 bits and
// rounded to the 64 of the x87 (long double is binary128 on ARM64 Linux).
#include "rx/Arithmetic.hpp"
#include "rx/Runtime.hpp"
#include <cstring>

namespace rx::x87 {

#if __LDBL_MANT_DIG__ == 113
using F = long double;
#else
using F = __float128;
#endif
using U = unsigned __int128;

enum Status : std::uint16_t { C0 = 1 << 8, C1 = 1 << 9, C2 = 1 << 10, C3 = 1 << 14 };

inline F FromParts(std::uint64_t mantissa, std::uint16_t top) {
    const U bits = (U(top) << 112) | (U(mantissa << 1) << 48);
    F value;
    std::memcpy(&value, &bits, 16);
    return value;
}

inline void ToParts(F value, std::uint64_t& mantissa, std::uint16_t& top) {
    U bits;
    std::memcpy(&bits, &value, 16);
    top = std::uint16_t(bits >> 112);
    const unsigned exponent = top & 0x7FFF;
    const U fraction = bits & ((U(1) << 112) - 1);
    mantissa = std::uint64_t(fraction >> 49);
    if (exponent == 0x7FFF) {
        mantissa |= std::uint64_t(1) << 63;
        if (fraction != 0) mantissa |= std::uint64_t(1) << 62;
        return;
    }
    if (exponent != 0) mantissa |= std::uint64_t(1) << 63;
    const std::uint64_t rest = std::uint64_t(fraction) & ((std::uint64_t(1) << 49) - 1);
    const std::uint64_t half = std::uint64_t(1) << 48;
    if (rest > half || (rest == half && (mantissa & 1))) {
        if (++mantissa == 0) {
            mantissa = std::uint64_t(1) << 63;
            ++top;
        } else if (exponent == 0 && (mantissa >> 63)) {
            ++top;
        }
    }
}

inline std::uint8_t* Slot(GuestContext* c, unsigned index) { return c->x87[(c->x87Top + index) & 7]; }
inline F Get(GuestContext* c, unsigned index) {
    std::uint64_t mantissa;
    std::uint16_t top;
    std::memcpy(&mantissa, Slot(c, index), 8);
    std::memcpy(&top, Slot(c, index) + 8, 2);
    return FromParts(mantissa, top);
}
inline void Set(GuestContext* c, unsigned index, F value) {
    std::uint64_t mantissa;
    std::uint16_t top;
    ToParts(value, mantissa, top);
    std::memcpy(Slot(c, index), &mantissa, 8);
    std::memcpy(Slot(c, index) + 8, &top, 2);
}
inline void Down(GuestContext* c) { c->x87Top = (c->x87Top - 1) & 7; }
inline void Pop(GuestContext* c) { c->x87Top = (c->x87Top + 1) & 7; }
inline void Push(GuestContext* c, F value) { Down(c); Set(c, 0, value); }

inline F Load32(std::uint64_t ea) { float v; std::memcpy(&v, reinterpret_cast<const void*>(ea), 4); return v; }
inline F Load64(std::uint64_t ea) { double v; std::memcpy(&v, reinterpret_cast<const void*>(ea), 8); return v; }
inline void Store32(GuestContext* c, std::uint64_t ea) { const float v = float(Get(c, 0)); std::memcpy(reinterpret_cast<void*>(ea), &v, 4); }
inline void Store64(GuestContext* c, std::uint64_t ea) { const double v = double(Get(c, 0)); std::memcpy(reinterpret_cast<void*>(ea), &v, 8); }
// 80 bits are moved as they are.
inline void PushLoad80(GuestContext* c, std::uint64_t ea) { Down(c); std::memcpy(Slot(c, 0), reinterpret_cast<const void*>(ea), 10); }
inline void Store80(GuestContext* c, std::uint64_t ea) { std::memcpy(reinterpret_cast<void*>(ea), Slot(c, 0), 10); }
inline void PushCopy(GuestContext* c, unsigned index) { std::uint8_t v[16]; std::memcpy(v, Slot(c, index), 16); Down(c); std::memcpy(Slot(c, 0), v, 16); }
inline void CopyTo(GuestContext* c, unsigned index) { if (index) std::memcpy(Slot(c, index), Slot(c, 0), 16); }
inline void CopyFrom(GuestContext* c, unsigned index) { if (index) std::memcpy(Slot(c, 0), Slot(c, index), 16); }
inline void Exchange(GuestContext* c, unsigned index) {
    std::uint8_t a[16], b[16];
    std::memcpy(a, Slot(c, 0), 16);
    std::memcpy(b, Slot(c, index), 16);
    std::memcpy(Slot(c, 0), b, 16);
    std::memcpy(Slot(c, index), a, 16);
}
inline void ChangeSign(GuestContext* c) { Slot(c, 0)[9] ^= 0x80; }
inline void Absolute(GuestContext* c) { Slot(c, 0)[9] &= 0x7F; }

template <typename T>
inline F LoadInt(std::uint64_t ea) { T v; std::memcpy(&v, reinterpret_cast<const void*>(ea), sizeof(T)); return F(v); }

// The value rounded to a whole number: 0 nearest (even), 1 down, 2 up, 3 towards zero.
inline F Whole(F value, unsigned mode) {
    const F limit = F(std::uint64_t(1) << 63);
    if (!(value < limit && value > -limit)) return value;
    F whole = F(static_cast<std::int64_t>(value));
    const F rest = value - whole;
    if (rest == 0) return value;
    const bool negative = value < 0;
    const F size = negative ? -rest : rest;
    if (mode == 0) {
        if (size > F(0.5) || (size == F(0.5) && (static_cast<std::int64_t>(whole) & 1))) whole += negative ? F(-1) : F(1);
    } else if (mode == 1) {
        if (negative) whole -= 1;
    } else if (mode == 2) {
        if (!negative) whole += 1;
    }
    if (whole == 0 && negative) whole = -F(0);
    return whole;
}
inline unsigned Rounding(const GuestContext* c) { return (c->x87Control >> 10) & 3; }
template <typename T>
inline void StoreInt(GuestContext* c, std::uint64_t ea, unsigned mode) {
    const F value = Whole(Get(c, 0), mode);
    const F limit = F(std::uint64_t(1) << (sizeof(T) * 8 - 1));
    const T v = value >= -limit && value < limit ? static_cast<T>(static_cast<std::int64_t>(value)) : static_cast<T>(std::uint64_t(1) << (sizeof(T) * 8 - 1));
    std::memcpy(reinterpret_cast<void*>(ea), &v, sizeof(T));
}

inline F SquareRoot(F value) {
    if (!(value > 0)) return value == 0 ? value : (value - value) / (value - value);
    U bits;
    std::memcpy(&bits, &value, 16);
    if ((bits >> 112) == 0x7FFF) return value;
    // An even power of two aside, then Newton from the double's root.
    int exponent = int(bits >> 112) - 16383;
    F scale = 1;
    if (exponent == -16383) { value *= F(std::uint64_t(1) << 62) * F(std::uint64_t(1) << 62); std::memcpy(&bits, &value, 16); exponent = int(bits >> 112) - 16383; scale = 1 / (F(std::uint64_t(1) << 62)); }
    const int half = (exponent - (exponent & 1)) / 2;
    const U one = (bits & ((U(1) << 112) - 1)) | (U(16383 + (exponent & 1)) << 112);
    F m;
    std::memcpy(&m, &one, 16);
    F r = __builtin_sqrt(double(m));
    r = (r + m / r) / 2;
    r = (r + m / r) / 2;
    const U power = U(16383 + half) << 112;
    F p;
    std::memcpy(&p, &power, 16);
    return r * p * scale;
}

inline void Compare(GuestContext* c, F a, F b) {
    c->x87Status = std::uint16_t(c->x87Status & ~(C0 | C1 | C2 | C3)) | (a > b ? 0 : a < b ? C0 : a == b ? C3 : C0 | C2 | C3);
}
inline void CompareFlags(Flags& flags, F a, F b) {
    const bool none = !(a > b) && !(a < b) && !(a == b);
    flags.zf = a == b || none;
    flags.pf = none;
    flags.cf = a < b || none;
    flags.of = flags.sf = flags.af = false;
}
inline void Examine(GuestContext* c) {
    std::uint64_t mantissa;
    std::uint16_t top;
    std::memcpy(&mantissa, Slot(c, 0), 8);
    std::memcpy(&top, Slot(c, 0) + 8, 2);
    const unsigned e = top & 0x7FFF;
    const unsigned kind = e == 0x7FFF ? (mantissa << 1 ? C0 : C0 | C2) : mantissa == 0 ? C3 : e == 0 ? C2 | C3 : C2;
    c->x87Status = std::uint16_t(c->x87Status & ~(C0 | C1 | C2 | C3)) | kind | (top >> 15 ? C1 : 0);
}

// fprem and fprem1, exact, with whole mantissas. The quotient's low bits go to C0, C3, C1.
inline void Remainder(GuestContext* c, bool nearest) {
    F a = Get(c, 0), b = Get(c, 1);
    std::uint16_t status = c->x87Status & ~(C0 | C1 | C2 | C3);
    std::uint64_t ma, mb;
    std::uint16_t ta, tb;
    ToParts(a, ma, ta);
    ToParts(b, mb, tb);
    int ea = ta & 0x7FFF, eb = tb & 0x7FFF;
    if (a != a || b != b || ea == 0x7FFF || b == 0) {
        Set(c, 0, a != a ? a : b != b ? b : (a - a) / (a - a));
    } else if (a != 0 && eb != 0x7FFF) {
        if (ea == 0) ea = 1;
        if (eb == 0) eb = 1;
        for (; !(ma >> 63); ma <<= 1) --ea;
        for (; !(mb >> 63); mb <<= 1) --eb;
        std::uint64_t quotient = 0;
        U rest = ma;
        if (ea >= eb) {
            for (int n = ea - eb;; --n) {
                quotient <<= 1;
                if (rest >= mb) { rest -= mb; quotient |= 1; }
                if (n == 0) break;
                rest <<= 1;
            }
            ea = eb;
        }
        // rest * 2^ea against mb * 2^eb
        bool negative = false;
        if (nearest && ea >= eb - 1) {
            const U twice = ea == eb ? rest * 2 : rest;
            if (twice > mb || (twice == mb && (quotient & 1))) {
                rest = ea == eb ? U(mb) - rest : U(mb) * 2 - rest;
                negative = true;
                ++quotient;
            }
        }
        F r = F(std::uint64_t(rest >> 32)) * F(std::uint64_t(1) << 32) + F(std::uint64_t(rest) & 0xFFFFFFFFu);
        for (int left = ea - 16383 - 63; left != 0 && r != 0;) {
            const int step = left > 60 ? 60 : left < -60 ? -60 : left;
            r = step > 0 ? r * F(std::uint64_t(1) << step) : r / F(std::uint64_t(1) << -step);
            left -= step;
        }
        Set(c, 0, ((ta >> 15) != 0) != negative ? -r : r);
        status |= (quotient & 4 ? C0 : 0) | (quotient & 2 ? C3 : 0) | (quotient & 1 ? C1 : 0);
    }
    c->x87Status = status;
}

inline void Scale(GuestContext* c) {
    F value = Get(c, 0);
    const F by = Get(c, 1);
    if (by != by) { Set(c, 0, by); return; }
    int left = by > F(40000) ? 40000 : by < F(-40000) ? -40000 : static_cast<int>(by);
    for (; left != 0 && value != 0 && value == value;) {
        const int step = left > 60 ? 60 : left < -60 ? -60 : left;
        value = step > 0 ? value * F(std::uint64_t(1) << step) : value / F(std::uint64_t(1) << -step);
        left -= step;
    }
    Set(c, 0, value);
}

inline std::uint16_t StatusWord(const GuestContext* c) { return std::uint16_t((c->x87Status & ~0x3800) | ((c->x87Top & 7) << 11)); }
inline void SetStatusWord(GuestContext* c, std::uint16_t value) { c->x87Status = value & ~0x3800; c->x87Top = (value >> 11) & 7; }
inline void StoreEnvironment(GuestContext* c, std::uint64_t ea) {
    const std::uint32_t words[7] = {0xFFFF0000u | c->x87Control, 0xFFFF0000u | StatusWord(c), 0xFFFF0000u | c->x87Tag, 0, 0, 0, 0xFFFF0000u};
    std::memcpy(reinterpret_cast<void*>(ea), words, sizeof(words));
    c->x87Control |= 0x3F;
}
inline void LoadEnvironment(GuestContext* c, std::uint64_t ea) {
    std::uint32_t words[7];
    std::memcpy(words, reinterpret_cast<const void*>(ea), sizeof(words));
    c->x87Control = std::uint16_t(words[0]);
    SetStatusWord(c, std::uint16_t(words[1]));
    c->x87Tag = std::uint16_t(words[2]);
}

inline V128 CarrylessMultiply(std::uint64_t a, std::uint64_t b) {
    U product = 0;
    for (int i = 0; i < 64; ++i) if ((b >> i) & 1) product ^= U(a) << i;
    return V128{std::uint64_t(product), std::uint64_t(product >> 64)};
}

// pcmpistri: the texts end at their first zero.
inline std::uint32_t CompareText(Flags& flags, const void* left, const void* right, unsigned mode) {
    std::int32_t a[16], b[16];
    const bool wide = mode & 1, sign = mode & 2;
    const int n = wide ? 8 : 16;
    const auto fill = [&](std::int32_t* out, const void* from) {
        int length = n;
        for (int i = n - 1; i >= 0; --i) {
            if (wide) { std::uint16_t v; std::memcpy(&v, static_cast<const char*>(from) + i * 2, 2); out[i] = sign ? std::int16_t(v) : v; }
            else { std::uint8_t v; std::memcpy(&v, static_cast<const char*>(from) + i, 1); out[i] = sign ? std::int8_t(v) : v; }
            if (out[i] == 0) length = i;
        }
        return length;
    };
    const int la = fill(a, left), lb = fill(b, right);
    std::uint32_t found = 0;
    for (int j = 0; j < n; ++j) {
        bool hit = false;
        switch ((mode >> 2) & 3) {
        case 0: for (int i = 0; i < la && j < lb; ++i) hit |= a[i] == b[j]; break;
        case 1: for (int i = 0; i + 1 < la && j < lb; i += 2) hit |= a[i] <= b[j] && b[j] <= a[i + 1]; break;
        case 2: hit = j < la && j < lb ? a[j] == b[j] : j >= la && j >= lb; break;
        default:
            hit = true;
            for (int i = 0; i < la && i + j < n; ++i) if (i + j >= lb || a[i] != b[i + j]) hit = false;
        }
        found |= std::uint32_t(hit) << j;
    }
    const std::uint32_t all = (1u << n) - 1;
    if ((mode & 0x30) == 0x10) found ^= all;
    else if ((mode & 0x30) == 0x30) found ^= (1u << lb) - 1;
    flags.cf = found != 0;
    flags.zf = lb < n;
    flags.sf = la < n;
    flags.of = found & 1;
    flags.af = flags.pf = false;
    return found == 0 ? n : (mode & 0x40) ? 31 - __builtin_clz(found) : __builtin_ctz(found);
}

}

#endif
