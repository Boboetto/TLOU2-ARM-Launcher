#ifndef CORE_RECOMPILER_INCLUDE_RX_STD_HPP
#define CORE_RECOMPILER_INCLUDE_RX_STD_HPP

#if defined(RX_FREESTANDING)

#ifndef offsetof
#define offsetof(type, member) __builtin_offsetof(type, member)
#endif

extern "C" {
void* memcpy(void* __restrict destination, const void* __restrict source, __SIZE_TYPE__ bytes) noexcept __attribute__((nonnull(1, 2)));
void* memmove(void* destination, const void* source, __SIZE_TYPE__ bytes) noexcept __attribute__((nonnull(1, 2)));
void* memset(void* destination, int value, __SIZE_TYPE__ bytes) noexcept __attribute__((nonnull(1)));
double sqrt(double value) noexcept;
double trunc(double value) noexcept __attribute__((const));
double floor(double value) noexcept __attribute__((const));
double ceil(double value) noexcept __attribute__((const));
double nearbyint(double value) noexcept;
double fma(double left, double right, double addend) noexcept;
}

namespace std {

using size_t = __SIZE_TYPE__;
using ptrdiff_t = __PTRDIFF_TYPE__;
using int8_t = __INT8_TYPE__;
using int16_t = __INT16_TYPE__;
using int32_t = __INT32_TYPE__;
using int64_t = __INT64_TYPE__;
using uint8_t = __UINT8_TYPE__;
using uint16_t = __UINT16_TYPE__;
using uint32_t = __UINT32_TYPE__;
using uint64_t = __UINT64_TYPE__;
using intptr_t = __INTPTR_TYPE__;
using uintptr_t = __UINTPTR_TYPE__;

using ::memcpy;
using ::memmove;
using ::memset;
using ::sqrt;
using ::trunc;
using ::floor;
using ::ceil;
using ::nearbyint;
using ::fma;

template <bool Condition, typename True, typename False>
struct conditional {
    using type = True;
};

template <typename True, typename False>
struct conditional<false, True, False> {
    using type = False;
};

template <bool Condition, typename True, typename False>
using conditional_t = typename conditional<Condition, True, False>::type;

template <typename T>
struct make_signed;

template <typename T>
struct make_unsigned;

template <typename T>
struct numeric_limits;

#define RX_STD_INTEGER(Signed, Unsigned, Minimum, Maximum, UnsignedMaximum) \
    template <> struct make_signed<Signed> { using type = Signed; }; \
    template <> struct make_signed<Unsigned> { using type = Signed; }; \
    template <> struct make_unsigned<Signed> { using type = Unsigned; }; \
    template <> struct make_unsigned<Unsigned> { using type = Unsigned; }; \
    template <> struct numeric_limits<Signed> { \
        static constexpr bool is_specialized = true; \
        static constexpr bool is_signed = true; \
        static constexpr int digits = sizeof(Signed) * 8 - 1; \
        static constexpr Signed min() noexcept { return Minimum; } \
        static constexpr Signed lowest() noexcept { return Minimum; } \
        static constexpr Signed max() noexcept { return Maximum; } \
    }; \
    template <> struct numeric_limits<Unsigned> { \
        static constexpr bool is_specialized = true; \
        static constexpr bool is_signed = false; \
        static constexpr int digits = sizeof(Unsigned) * 8; \
        static constexpr Unsigned min() noexcept { return 0; } \
        static constexpr Unsigned lowest() noexcept { return 0; } \
        static constexpr Unsigned max() noexcept { return UnsignedMaximum; } \
    };

RX_STD_INTEGER(signed char, unsigned char, -__SCHAR_MAX__ - 1, __SCHAR_MAX__, static_cast<unsigned char>(__SCHAR_MAX__ * 2u + 1u))
RX_STD_INTEGER(short, unsigned short, -__SHRT_MAX__ - 1, __SHRT_MAX__, static_cast<unsigned short>(__SHRT_MAX__ * 2u + 1u))
RX_STD_INTEGER(int, unsigned int, -__INT_MAX__ - 1, __INT_MAX__, __INT_MAX__ * 2u + 1u)
RX_STD_INTEGER(long, unsigned long, -__LONG_MAX__ - 1, __LONG_MAX__, __LONG_MAX__ * 2ul + 1ul)
RX_STD_INTEGER(long long, unsigned long long, -__LONG_LONG_MAX__ - 1, __LONG_LONG_MAX__, __LONG_LONG_MAX__ * 2ull + 1ull)

#undef RX_STD_INTEGER

template <typename T>
using make_signed_t = typename make_signed<T>::type;

template <typename T>
using make_unsigned_t = typename make_unsigned<T>::type;

template <typename To, typename From>
constexpr To bit_cast(const From& value) noexcept {
    static_assert(sizeof(To) == sizeof(From), "bit_cast requires equal sizes");
    return __builtin_bit_cast(To, value);
}

constexpr bool isnan(float value) noexcept { return __builtin_isnan(value); }
constexpr bool isnan(double value) noexcept { return __builtin_isnan(value); }
inline float sqrt(float value) noexcept { return __builtin_sqrtf(value); }
inline float trunc(float value) noexcept { return __builtin_truncf(value); }
inline float floor(float value) noexcept { return __builtin_floorf(value); }
inline float ceil(float value) noexcept { return __builtin_ceilf(value); }
inline float nearbyint(float value) noexcept { return __builtin_nearbyintf(value); }
inline float fma(float left, float right, float addend) noexcept { return __builtin_fmaf(left, right, addend); }

template <typename T, size_t Count>
struct array {
    T elements[Count];

    constexpr T& operator[](size_t index) noexcept { return elements[index]; }
    constexpr const T& operator[](size_t index) const noexcept { return elements[index]; }
    constexpr T* data() noexcept { return elements; }
    constexpr const T* data() const noexcept { return elements; }
    static constexpr size_t size() noexcept { return Count; }
};

}

#else

#include <array>
#include <bit>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <type_traits>

#endif

#endif
