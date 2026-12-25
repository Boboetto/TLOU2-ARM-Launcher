#ifndef CORE_RECOMPILER_INCLUDE_RX_JUMPS_HPP
#define CORE_RECOMPILER_INCLUDE_RX_JUMPS_HPP

#include "rx/Runtime.hpp"

#define RX_HOST_SYMBOL_TEXT(prefix, name) #prefix name
#define RX_HOST_SYMBOL_EXPAND(prefix, name) RX_HOST_SYMBOL_TEXT(prefix, name)
#define RX_HOST_SYMBOL(name) RX_HOST_SYMBOL_EXPAND(__USER_LABEL_PREFIX__, name)

extern "C" [[gnu::returns_twice]] int rx_host_setjmp(void* buffer) __asm__(RX_HOST_SYMBOL("_setjmp"));
extern "C" [[noreturn]] void rx_host_longjmp(void* buffer, int value) __asm__(RX_HOST_SYMBOL("_longjmp"));

namespace rx {

inline constexpr std::uint64_t JumpReturnOffset = 0;
inline constexpr std::uint64_t JumpRbxOffset = 8;
inline constexpr std::uint64_t JumpRspOffset = 16;
inline constexpr std::uint64_t JumpRbpOffset = 24;
inline constexpr std::uint64_t JumpR12Offset = 32;
inline constexpr std::uint64_t JumpX87ControlOffset = 64;
inline constexpr std::uint64_t JumpMxcsrOffset = 68;
inline constexpr std::uint64_t JumpMaskSavedOffset = 88;
inline constexpr unsigned JumpAnchorCount = 256;

struct JumpAnchor {
    std::uint64_t buffer;
    std::uint64_t rsp;
    alignas(16) unsigned char host[512];
};

// One table for all threads: a fiber of the game may go on in another thread between setjmp and longjmp.
struct JumpAnchors {
    JumpAnchor slots[JumpAnchorCount];
    unsigned next;
    unsigned char busy;

    void Lock() {
        while (__atomic_test_and_set(&busy, __ATOMIC_ACQUIRE)) {
        }
    }
    void Unlock() { __atomic_clear(&busy, __ATOMIC_RELEASE); }
};

inline JumpAnchors jumpAnchors{};

[[gnu::always_inline]] inline void GuestSetJump(GuestContext* context, std::uint64_t buffer, std::uint64_t returnAddress) {
    Store<std::uint64_t>(buffer + JumpReturnOffset, returnAddress);
    Store<std::uint64_t>(buffer + JumpRbxOffset, context->gpr[Rbx]);
    Store<std::uint64_t>(buffer + JumpRspOffset, context->gpr[Rsp]);
    Store<std::uint64_t>(buffer + JumpRbpOffset, context->gpr[Rbp]);
    for (std::uint32_t index = 0; index < 4; ++index) Store<std::uint64_t>(buffer + JumpR12Offset + index * 8, context->gpr[R12 + index]);
    Store<std::uint16_t>(buffer + JumpX87ControlOffset, context->x87Control);
    Store<std::uint32_t>(buffer + JumpMxcsrOffset, context->mxcsr);
    Store<std::int32_t>(buffer + JumpMaskSavedOffset, 0);
}

inline void* JumpAnchorFor(GuestContext* context, std::uint64_t buffer) {
    JumpAnchors& anchors = jumpAnchors;
    anchors.Lock();
    JumpAnchor* chosen = nullptr;
    for (auto& slot : anchors.slots) {
        if (slot.buffer == buffer) {
            chosen = &slot;
            break;
        }
    }
    if (chosen == nullptr) {
        for (auto& slot : anchors.slots) {
            if (slot.buffer == 0) {
                chosen = &slot;
                break;
            }
        }
    }
    if (chosen == nullptr) {
        chosen = &anchors.slots[anchors.next % JumpAnchorCount];
        ++anchors.next;
    }
    chosen->buffer = buffer;
    chosen->rsp = context->gpr[Rsp];
    anchors.Unlock();
    return chosen->host;
}

[[noreturn]] inline void GuestLongJump(GuestContext* context, std::uint64_t buffer, std::int32_t value) {
    const std::uint64_t rsp = Load<std::uint64_t>(buffer + JumpRspOffset);
    JumpAnchor* anchor = nullptr;
    jumpAnchors.Lock();
    for (auto& slot : jumpAnchors.slots) {
        if (slot.buffer == buffer && slot.rsp == rsp) {
            anchor = &slot;
            break;
        }
    }
    jumpAnchors.Unlock();
    if (anchor == nullptr) Unimplemented(context, Load<std::uint64_t>(buffer + JumpReturnOffset), "longjmp to a jump buffer that no recompiled setjmp on this thread filled");
    context->gpr[Rbx] = Load<std::uint64_t>(buffer + JumpRbxOffset);
    context->gpr[Rsp] = rsp;
    context->gpr[Rbp] = Load<std::uint64_t>(buffer + JumpRbpOffset);
    for (std::uint32_t index = 0; index < 4; ++index) context->gpr[R12 + index] = Load<std::uint64_t>(buffer + JumpR12Offset + index * 8);
    context->x87Control = Load<std::uint16_t>(buffer + JumpX87ControlOffset);
    context->mxcsr = Load<std::uint32_t>(buffer + JumpMxcsrOffset);
    context->gpr[Rax] = static_cast<std::uint32_t>(value != 0 ? value : 1);
    rx_host_longjmp(anchor->host, 1);
}

}

#endif
