#ifndef CORE_RECOMPILER_INCLUDE_RX_RUNTIME_HPP
#define CORE_RECOMPILER_INCLUDE_RX_RUNTIME_HPP

#include "rx/GuestContext.hpp"

#include "rx/Std.hpp"

namespace rx {

#if defined(__aarch64__) && defined(__clang__)
#define RX_NEON 1
struct V128 {
    typedef std::uint64_t Raw __attribute__((vector_size(16)));
    Raw raw;
    V128() = default;
    [[gnu::always_inline]] V128(std::uint64_t low, std::uint64_t high) : raw{low, high} {}
    [[gnu::always_inline]] explicit V128(Raw value) : raw(value) {}
    [[gnu::always_inline]] std::uint64_t LowHalf() const { return raw[0]; }
    [[gnu::always_inline]] std::uint64_t HighHalf() const { return raw[1]; }
    __declspec(property(get = LowHalf)) std::uint64_t lo;
    __declspec(property(get = HighHalf)) std::uint64_t hi;
};
#else
struct V128 {
    std::uint64_t lo;
    std::uint64_t hi;
};
#endif

template <typename T>
[[gnu::always_inline]] inline T Load(std::uint64_t address) {
    T value;
    std::memcpy(&value, reinterpret_cast<const void*>(address), sizeof(value));
    return value;
}

template <typename T>
[[gnu::always_inline]] inline void Store(std::uint64_t address, T value) {
    std::memcpy(reinterpret_cast<void*>(address), &value, sizeof(value));
}

template <typename T>
[[gnu::always_inline]] inline T LoadShared(std::uint64_t address) {
#if defined(RX_RELAXED_MEMORY)
    return Load<T>(address);
#else
#if defined(RX_TRAP_UNALIGNED)
    // Within 16 bytes the core reads unaligned as well (FEAT_LSE2). Beyond, it raises SIGBUS and the
    // emulator turns this instruction into a plain load, once (guest_cpu_handle_fault).
    return __atomic_load_n(reinterpret_cast<const T*>(address), __ATOMIC_ACQUIRE);
#endif
    if ((address & (sizeof(T) - 1)) == 0) return __atomic_load_n(reinterpret_cast<const T*>(address), __ATOMIC_ACQUIRE);
    const T value = Load<T>(address);
    __atomic_thread_fence(__ATOMIC_ACQUIRE);
    return value;
#endif
}

template <typename T>
[[gnu::always_inline]] inline void StoreShared(std::uint64_t address, T value) {
#if defined(RX_RELAXED_MEMORY)
    Store<T>(address, value);
#else
#if defined(RX_TRAP_UNALIGNED)
    __atomic_store_n(reinterpret_cast<T*>(address), value, __ATOMIC_RELEASE);
    return;
#endif
    if ((address & (sizeof(T) - 1)) == 0) {
        __atomic_store_n(reinterpret_cast<T*>(address), value, __ATOMIC_RELEASE);
        return;
    }
    __atomic_thread_fence(__ATOMIC_RELEASE);
    Store<T>(address, value);
#endif
}

[[gnu::always_inline]] inline V128 LoadVector(std::uint64_t address) {
    V128 value;
    std::memcpy(&value, reinterpret_cast<const void*>(address), sizeof(value));
    return value;
}

[[gnu::always_inline]] inline void StoreVector(std::uint64_t address, V128 value) {
    std::memcpy(reinterpret_cast<void*>(address), &value, sizeof(value));
}

[[gnu::always_inline]] inline V128 ContextVector(const GuestContext* context, int index) {
    V128 value;
    std::memcpy(&value, context->vector[index], sizeof(value));
    return value;
}

[[gnu::always_inline]] inline void SetContextVector(GuestContext* context, int index, V128 value) {
    std::memcpy(context->vector[index], &value, sizeof(value));
}

[[gnu::always_inline]] inline V128 ContextUpper(const GuestContext* context, int index) {
    V128 value;
    std::memcpy(&value, context->vector[index] + 16, sizeof(value));
    return value;
}

[[gnu::always_inline]] inline void SetContextUpper(GuestContext* context, int index, V128 value) {
    std::memcpy(context->vector[index] + 16, &value, sizeof(value));
}

[[gnu::always_inline]] inline bool EvenParity(std::uint64_t value) {
    return (__builtin_popcount(static_cast<unsigned>(value & 0xFF)) & 1) == 0;
}

[[gnu::always_inline]] inline std::uint64_t PackFlags(bool carry, bool parity, bool adjust, bool zero, bool sign, bool overflow) {
    return 0x2 | (carry ? CarryFlag : 0) | (parity ? ParityFlag : 0) | (adjust ? AdjustFlag : 0) | (zero ? ZeroFlag : 0) |
        (sign ? SignFlag : 0) | (overflow ? OverflowFlag : 0);
}

[[noreturn]] void Unimplemented(GuestContext* context, std::uint64_t address, const char* instruction);
[[gnu::cold]] void GuestCheck(GuestContext* context, std::uint64_t address);
[[noreturn]] void Trap(GuestContext* context, std::uint64_t address);
[[noreturn]] void DivideError(GuestContext* context, std::uint64_t address);
[[noreturn]] void UnknownTarget(GuestContext* context, std::uint64_t address, std::uint64_t target);
GuestFunction HostLookup(std::uint64_t address);
GuestContext* CurrentContext();
void RegisterGuestTls(std::uint64_t address, std::uint64_t fileSize, std::uint64_t memorySize, std::uint64_t alignment);
void RegisterGuestProcessParameters(std::uint64_t address, std::uint64_t size);
const void* GuestProcessParameters(std::uint64_t* size);
void RegisterGuestModule(GuestFunction (*lookup)(std::uint64_t), const std::uint64_t* base);
std::uint64_t ModuleBaseOf(std::uint64_t address);

}

#if defined(RX_DIRECT_TABLE)
#define RX_LOCAL __attribute__((visibility("hidden")))
#else
#define RX_LOCAL
#endif
#if defined(RX_FIXED_BASE)
// The emulator always loads the game there; rx_game_init refuses any other place.
inline constexpr std::uint64_t rx_module_base = RX_FIXED_BASE;
#else
extern "C" RX_LOCAL std::uint64_t rx_module_base;
#endif
extern "C" RX_LOCAL void rx_pause_on(std::uint64_t address, unsigned size);
extern "C" RX_LOCAL rx::GuestFunction rx_lookup(std::uint64_t address);

namespace rx {

#if defined(RX_DIRECT_TABLE)
}
namespace rx {
inline constexpr std::uint64_t DirectTableEntries = 0x26A0000 >> 4;
}
#if defined(RX_FIXED_BASE)
extern "C" __attribute__((visibility("hidden"))) rx::GuestFunction rx_direct_table[rx::DirectTableEntries];
#else
extern "C" __attribute__((visibility("hidden"))) rx::GuestFunction* rx_direct_table;
#endif
namespace rx {
#endif

[[gnu::always_inline]] inline void Dispatch(GuestContext* context, std::uint64_t source, std::uint64_t target) {
#if defined(RX_DIRECT_TABLE)
    if (const std::uint64_t slot = (target - rx_module_base) >> 4; __builtin_expect(slot < DirectTableEntries && (target & 15) == 0, 1)) {
        if (GuestFunction direct = rx_direct_table[slot]; __builtin_expect(direct != nullptr, 1)) {
            direct(context);
            return;
        }
    }
#endif
    GuestFunction function = rx_lookup(target);
    if (function == nullptr) function = HostLookup(target);
    if (function == nullptr) UnknownTarget(context, source, target);
    function(context);
}

}

#endif
