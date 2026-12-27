// SPDX-License-Identifier: GPL-2.0-or-later
// guest_cpu.h through FEXCore: the game's x86-64 code runs in FEX's JIT, each host thread with its own
// guest CPU state. Host functions are reached from the guest through stubs that end in `syscall`
// (dispatched by HandleSyscall below); guest functions are called with Context::HandleCallback.
#include "guest_cpu.h"
#include "fiber_registers.h"

#include <Common/Config.h>
#include <Common/HostFeatures.h>
#include <FEXCore/Config/Config.h>
#include <FEXCore/Core/CodeCache.h>
#include <FEXCore/Core/Context.h>
#include <FEXCore/Core/CoreState.h>
#include <FEXCore/Core/SignalDelegator.h>
#include <FEXCore/Core/X86Enums.h>
#include <FEXCore/Debug/InternalThreadState.h>
#include <FEXCore/HLE/SyscallHandler.h>
#include <execinfo.h>
#include <FEXCore/Utils/Allocator.h>
#include <FEXCore/Utils/AllocatorHooks.h>
#include <FEXCore/Utils/ArchHelpers/Arm64.h>
#include <FEXCore/Utils/LogManager.h>
#include <FEXCore/Utils/LongJump.h>
#include <FEXCore/Utils/SignalScopeGuards.h>
#include <FEXCore/Utils/TypeDefines.h>
#include <FEXCore/Utils/Threads.h>

#include <pthread.h>

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <string>
#include <shared_mutex>
#include <unordered_map>
#include <utility>
#include <vector>
#include <sys/mman.h>
#include <sys/uio.h>
#include <ucontext.h>
#include <unistd.h>

#ifdef TLOU_AOT_BRIDGE_CHECK
// AOT tool v1.3.0's GuestState layout (ABI v2). Fail at native build time
// if the currently pinned FEXCore CPUState is incompatible; do not silently
// reinterpret registers across AOT/FEX transitions.
using TlouFexState = FEXCore::Core::CPUState;
static_assert(sizeof(TlouFexState) == 1472);
static_assert(alignof(TlouFexState) == 64);
static_assert(offsetof(TlouFexState, rip) == 24);
static_assert(offsetof(TlouFexState, gregs) == 32);
static_assert(offsetof(TlouFexState, L1Pointer) == 160);
static_assert(offsetof(TlouFexState, avx_high) == 192);
static_assert(offsetof(TlouFexState, xmm) == 448);
static_assert(offsetof(TlouFexState, mxcsr) == 972);
static_assert(offsetof(TlouFexState, gs_cached) == 992);
static_assert(offsetof(TlouFexState, flags) == 1008);
static_assert(offsetof(TlouFexState, mm) == 1056);
static_assert(offsetof(TlouFexState, FCW) == 1200);
#endif

extern char** environ;

// cpu/host_call_arm64.S: calls `fn` with AAPCS64 arguments from `args`, stores x0, x1, v0, v1.
struct HostArgs {
    uint64_t x[8];
    uint64_t stack_count;
    const uint64_t* stack;
    __uint128_t v[8];
};
struct HostResult {
    uint64_t x[2];
    __uint128_t v[2];
};
extern "C" void guestcpu_host_call(void* fn, const HostArgs* args, HostResult* result);
static_assert(offsetof(HostArgs, stack_count) == 64 && offsetof(HostArgs, stack) == 72 && offsetof(HostArgs, v) == 80);
static_assert(offsetof(HostResult, v) == 16);

struct NativeCoro;
struct GuestFiberCpuState {
    FEXCore::Core::CPUState state;
    NativeCoro* coro = nullptr; // with a translated module: the coroutine this fiber continues in
};

// Fibers when the game runs translated (native) code: each fiber is a coroutine with its own host
// stack and guest register context (defined after the native runtime below).
bool NativeFibers();
void NativeFiberBind(GuestFiberCpuState* target);
void NativeFiberCreate(GuestFiberCpuState* target, uintptr_t entry, uintptr_t stack_top, uint64_t arg0,
                       uint64_t arg1, void* returned, int reset_fpu);
void NativeFiberSwitch();
void NativeFiberDispose(NativeCoro* coro);
uint64_t NativeFiberRbp(const NativeCoro* coro);

namespace {
using FEXCore::Core::CPUState;
using FEXCore::Core::InternalThreadState;

[[noreturn]] void Fatal(const char* message, uint64_t a = 0, uint64_t b = 0) {
    std::fprintf(stderr, "STOP: guest CPU: %s (%#llx, %#llx)\n", message, (unsigned long long)a, (unsigned long long)b);
    std::fflush(nullptr);
    _exit(21);
}

FEXCore::Context::Context* ctx;
void* (*low_map)(size_t, int);
bool wide_xmm;
unsigned tsc_shift;
FEXCore::ArchHelpers::Arm64::UnalignedHandlerType unaligned_type;

// Stubs: 16 bytes each in one region; the first holds CALLBACKRET (0f 3e), the end of guest code
// called by HandleCallback. A stub is `mov r10, rcx; syscall; ret`: syscall replaces RCX (the
// fourth argument) with the return RIP before HandleSyscall sees the registers.
constexpr size_t StubSize = 16;
constexpr size_t StubBytes = 1 << 20;
constexpr size_t SyscallOffset = 3;
unsigned char* stubs;
uintptr_t callback_ret;
void* stub_functions[StubBytes / StubSize];
bool stub_is_quick[StubBytes / StubSize];
constexpr int QuickCallsOn = 1;
const int* quick_calls = &QuickCallsOn;
std::atomic<size_t> stub_count;
std::mutex stub_lock;
std::unordered_map<void*, uintptr_t> stub_of;

struct Hook {
    uintptr_t address;
    GuestHook hook;
};
std::array<Hook, 64> hooks;
std::atomic<size_t> hook_count;

std::shared_mutex code_lock;
std::vector<std::pair<uintptr_t, size_t>> code_ranges;

constexpr size_t CallRetAlloc = InternalThreadState::CALLRET_STACK_SIZE + 2 * FEXCore::Utils::FEX_PAGE_SIZE;
constexpr size_t DefaultStack = 1024 * 1024;
// Above the stack top for calls not nested in guest code: host calls read a few stack argument
// slots beyond the caller's frame.
constexpr size_t StackHeadroom = 256;
// Stack argument slots copied for host functions: x6, x7 and then AAPCS64 stack slots.
constexpr unsigned HostStackSlots = 10;

struct GuestThread {
    InternalThreadState* thread;
    uintptr_t callret_alloc;
    uintptr_t stack_top;
    unsigned depth;
    // FEX 2612 keeps the GDT outside CPUState: each guest thread owns one.
    CPUState::gdt_segment gdt[32];
};
// The emulator is linked with this library, so that their places are known when it starts.
#define QUICK_TLS [[gnu::tls_model("initial-exec")]]
QUICK_TLS thread_local GuestThread* self;
QUICK_TLS thread_local GuestFiberCpuState* pending_fiber_switch = nullptr;
thread_local void (*pending_fiber_release)(void*) = nullptr;
thread_local void* pending_fiber_previous = nullptr;
std::mutex threads_lock;
std::vector<GuestThread*> threads;

uint64_t* Xmm(CPUState& s, unsigned i) {
    return wide_xmm ? s.xmm.avx.data[i] : s.xmm.sse.data[i];
}
uintptr_t DefaultCallRet(const GuestThread* t) {
    return reinterpret_cast<uintptr_t>(t->thread->CallRetStackBase) + InternalThreadState::CALLRET_STACK_SIZE / 4;
}

GuestThread* Current() {
    if (self) {
        return self;
    }
    FEXCore::Allocator::InitializeThread();
    auto* t = new GuestThread {};
    t->thread = ctx->CreateThread(nullptr);
    auto* frame = t->thread->CurrentFrame;
    void* alloc = mmap(nullptr, CallRetAlloc, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (alloc == MAP_FAILED) {
        Fatal("cannot allocate the call-return stack");
    }
    t->callret_alloc = reinterpret_cast<uintptr_t>(alloc);
    t->thread->CallRetStackBase = static_cast<char*>(alloc) + FEXCore::Utils::FEX_PAGE_SIZE;
    mprotect(t->thread->CallRetStackBase, InternalThreadState::CALLRET_STACK_SIZE, PROT_READ | PROT_WRITE);
    auto& s = frame->State;
    s.callret_sp = DefaultCallRet(t);
    // A flat 64-bit code segment, as the Linux kernel sets up.
    s.segment_arrays[CPUState::SEGMENT_ARRAY_INDEX_GDT] = t->gdt;
    s.segment_arrays[CPUState::SEGMENT_ARRAY_INDEX_LDT] = t->gdt;
    s.cs_idx = CPUState::DEFAULT_USER_CS << 3;
    auto* code = CPUState::GetSegmentFromIndex(s, s.cs_idx);
    CPUState::SetGDTBase(code, 0);
    CPUState::SetGDTLimit(code, 0xF'FFFFU);
    code->L = 1;
    s.cs_cached = 0;
    frame->Pointers.ThunkCallbackRet = callback_ret;
    {
        std::lock_guard lock(threads_lock);
        threads.push_back(t);
    }
    self = t;
    return t;
}

void InvalidateCode(uint64_t start, uint64_t length) {
    std::lock_guard lock(threads_lock);
    auto guard = FEXCore::GuardSignalDeferringSectionWithFallback(ctx->GetCodeInvalidationMutex(), self ? self->thread : nullptr);
    ctx->InvalidateCodeBuffersCodeRange(start, length);
    for (auto* t : threads) {
        ctx->InvalidateThreadCachedCodeRange(t->thread, start, length);
    }
}

// A guest call of a host function: SysV registers in, AAPCS64 call, SysV registers out.
void CallHost(CPUState& s, void* fn) {
    using namespace FEXCore::X86State;
    HostArgs args;
    args.x[0] = s.gregs[REG_RDI];
    args.x[1] = s.gregs[REG_RSI];
    args.x[2] = s.gregs[REG_RDX];
    args.x[3] = s.gregs[REG_R10];
    args.x[4] = s.gregs[REG_R8];
    args.x[5] = s.gregs[REG_R9];
    const auto* stack = reinterpret_cast<const uint64_t*>(s.gregs[REG_RSP] + 8);
    args.x[6] = stack[0];
    args.x[7] = stack[1];
    args.stack_count = HostStackSlots - 2;
    args.stack = stack + 2;
    for (unsigned i = 0; i < 8; ++i) {
        std::memcpy(&args.v[i], Xmm(s, i), sizeof(args.v[i]));
    }
    HostResult result;
    guestcpu_host_call(fn, &args, &result);
    s.gregs[REG_RAX] = result.x[0];
    s.gregs[REG_RDX] = result.x[1];
    std::memcpy(Xmm(s, 0), &result.v[0], sizeof(result.v[0]));
    std::memcpy(Xmm(s, 1), &result.v[1], sizeof(result.v[1]));
}

class Handler final : public FEXCore::HLE::SyscallHandler {
public:
    void HandleSyscall(FEXCore::Core::CpuStateFrame* frame) override {
        auto& s = frame->State;
        const uint64_t rip = s.rip;
        const uint64_t offset = rip - reinterpret_cast<uintptr_t>(stubs);
        if (offset < StubBytes && offset % StubSize == SyscallOffset) {
            void* fn = stub_functions[offset / StubSize];
            if (!fn) {
                Fatal("call of an unregistered host stub", rip);
            }
            CallHost(s, fn);
            // A libSceFiber callback may resume another suspended x86-64
            // continuation. Apply guest registers only after the AAPCS callback
            // has returned, so CallHost cannot clobber the selected registers.
            if (pending_fiber_switch) {
                if (NativeFibers()) {
                    Fatal("fiber switch from JIT-run code while fibers are native coroutines", rip);
                }
                auto* destination = pending_fiber_switch;
                pending_fiber_switch = nullptr;
                auto release = pending_fiber_release;
                auto previous = pending_fiber_previous;
                pending_fiber_release = nullptr;
                pending_fiber_previous = nullptr;
                RestoreFiberRegisters(s, destination->state);
                // Publish Idle only once neither the callback nor dispatcher
                // can touch the old continuation. Another worker may take it.
                if (release) release(previous);
            } else {
                s.rip = rip + 2;
            }
            return;
        }
        for (size_t i = 0, n = hook_count.load(std::memory_order_acquire); i < n; ++i) {
            if (hooks[i].address != rip) {
                continue;
            }
            GuestRegs regs;
            std::memcpy(regs.gpr, s.gregs, sizeof(regs.gpr));
            regs.rip = rip;
            hooks[i].hook(&regs);
            std::memcpy(s.gregs, regs.gpr, sizeof(regs.gpr));
            s.rip = regs.rip;
            return;
        }
        Fatal("the game executed a syscall instruction (rip, rax)", rip, s.gregs[FEXCore::X86State::REG_RAX]);
    }
    FEXCore::HLE::ExecutableRangeInfo QueryGuestExecutableRange(InternalThreadState*, uint64_t address) override {
        std::shared_lock lock(code_lock);
        for (const auto& [base, size] : code_ranges) {
            if (address - base < size) {
                return {base, size, false};
            }
        }
        return {0, 0, false};
    }
    std::optional<FEXCore::ExecutableFileSectionInfo> LookupExecutableFileSection(InternalThreadState*, uint64_t) override {
        return std::nullopt;
    }
    void InvalidateGuestCodeRange(InternalThreadState*, uint64_t start, uint64_t length) override {
        InvalidateCode(start, length);
    }
};

class Delegator final : public FEXCore::SignalDelegator {
public:
    uintptr_t GetThunkCallbackRET() const override {
        return callback_ret;
    }
};

Handler handler;
Delegator delegator;

// FEXCore starts internal threads (code cache service) through the frontend: plain pthreads here.
class HostThread final : public FEXCore::Threads::Thread {
public:
    HostThread(FEXCore::Threads::ThreadFunc func, void* arg, const char* name) {
        if (pthread_create(&handle, nullptr, func, arg) != 0) {
            Fatal("cannot create a FEX internal thread");
        }
        running = true;
        if (name) {
            char short_name[16]{};
            std::strncpy(short_name, name, sizeof(short_name) - 1);
            pthread_setname_np(handle, short_name);
        }
    }
    ~HostThread() override {
        if (running) {
            pthread_detach(handle);
        }
    }
    bool joinable() override { return running; }
    bool join(void** ret) override {
        if (!running || pthread_join(handle, ret) != 0) return false;
        running = false;
        return true;
    }
    bool detach() override {
        if (!running || pthread_detach(handle) != 0) return false;
        running = false;
        return true;
    }
    bool IsSelf() override { return pthread_equal(handle, pthread_self()); }

private:
    pthread_t handle{};
    bool running{};
};

fextl::unique_ptr<FEXCore::Threads::Thread> CreateHostThread(FEXCore::Threads::ThreadFunc func, void* arg,
                                                             FEXCore::Threads::Flags, const char* name) {
    return fextl::make_unique<HostThread>(func, arg, name);
}

void LogMessage(LogMan::DebugLevels level, const char* message) {
    static const bool verbose = std::getenv("SHADPS4_FEX_LOG") != nullptr;
    if (level <= LogMan::ERROR || verbose) {
        std::fprintf(stderr, "FEX %s: %s\n", LogMan::DebugLevelStr(level), message);
    }
}
void LogAssert(const char* message) {
    Fatal(message);
}

// Linux arm64 signal frame: records in uc_mcontext.__reserved; the FP/SIMD one holds v0-v31.
struct FpsimdRecord {
    uint32_t magic, size;
    uint32_t fpsr, fpcr;
    __uint128_t v[32];
};
constexpr uint32_t FpsimdMagic = 0x46508001;
FpsimdRecord* Fpsimd(ucontext_t* uc) {
    auto* at = reinterpret_cast<unsigned char*>(uc->uc_mcontext.__reserved);
    auto* end = at + sizeof(uc->uc_mcontext.__reserved);
    while (at + 8 <= end) {
        uint32_t magic, size;
        std::memcpy(&magic, at, 4);
        std::memcpy(&size, at + 4, 4);
        if (magic == FpsimdMagic) {
            return reinterpret_cast<FpsimdRecord*>(at);
        }
        if (!magic || size < 8) {
            break;
        }
        at += size;
    }
    return nullptr;
}

uint64_t ReadGuest(uintptr_t address) {
    uint64_t value = 0;
    iovec local {&value, sizeof(value)}, remote {reinterpret_cast<void*>(address), sizeof(value)};
    return process_vm_readv(getpid(), &local, 1, &remote, 1, 0) == sizeof(value) ? value : 0;
}
} // namespace

extern "C" {
void guest_cpu_init(void* (*map)(size_t size, int prot)) {
    low_map = map;
    // FEXCore's allocator maps its first arena on first use: before the free address space
    // above 47 bits is listed and claimed, so that the arena does not land in a listed gap.
    FEXCore::Allocator::free(FEXCore::Allocator::malloc(64));
    FEXCore::Allocator::Setup48BitAllocatorIfExists(sysconf(_SC_PAGESIZE));
    // FEXCore's allocator must outlive the static destructors that would free it.
    std::atexit(FEXCore::Allocator::ClearHooks);
    FEXCore::Threads::Thread::SetInternalPointers({.CreateThread = CreateHostThread, .CleanupAfterFork = [] {}});
    LogMan::Throw::InstallHandler(LogAssert);
    LogMan::Msg::InstallHandler(LogMessage);
    FEX::Config::LoadConfig("shadps4", environ);
    FEXCore::Config::ReloadMetaLayer();
    FEXCore::Config::Set(FEXCore::Config::CONFIG_IS64BIT_MODE, "1");
    // The launcher ships gow3-fex-compatible.json, but this embedded
    // FEXCore entrypoint loads the bb-probe profile. Set the L1 policy
    // explicitly before CreateNewContext instead of assuming the JSON was
    // applied. DynamicL1Cache saves memory but, per FEX's option metadata,
    // can cause JIT cache resizing stutters. This device-oriented profile
    // keeps a fixed L1 unless SHADPS4_FEX_DYNAMIC_L1=1 is explicitly selected.
    // Preserve FEX's default TSO barriers for guest threading correctness.
    const bool dynamic_l1 = [] {
        const char* value = std::getenv("SHADPS4_FEX_DYNAMIC_L1");
        return value && value[0] == '1';
    }();
    FEXCore::Config::Set(FEXCore::Config::CONFIG_DYNAMICL1CACHE,
                         dynamic_l1 ? "1" : "0");
    // The AOT compiler defaults to *different* TSO/x87 options. Log the
    // actual FEX profile so a later hybrid runtime cannot guess.
    std::printf("guest cpu FEX config: dynamic_l1=%d disk_cache=unchanged tso=%d "
                "vector_tso=%d memcpy_tso=%d x87_reduced=%d\n",
                int(dynamic_l1),
                int(FEXCore::Config::Get_TSOENABLED()()),
                int(FEXCore::Config::Get_VECTORTSOENABLED()()),
                int(FEXCore::Config::Get_MEMCPYSETTSOENABLED()()),
                int(FEXCore::Config::Get_X87REDUCEDPRECISION()()));
    const auto features = FEX::FetchHostFeatures(true);
    wide_xmm = features.SupportsAVX() && features.SupportsSVE256();
    ctx = FEXCore::Context::Context::CreateNewContext(features).release();
    ctx->SetSignalDelegator(&delegator);
    ctx->SetSyscallHandler(&handler);
    if (!ctx->InitCore()) {
        Fatal("FEXCore initialization failed");
    }
    unaligned_type = FEXCore::Config::Get_HALFBARRIERTSOENABLED()() ? FEXCore::ArchHelpers::Arm64::UnalignedHandlerType::HalfBarrier :
                                                                       FEXCore::ArchHelpers::Arm64::UnalignedHandlerType::NonAtomic;
    uint64_t frequency;
    asm volatile("mrs %0, cntfrq_el0" : "=r"(frequency));
    if (FEXCore::Config::Get_SMALLTSCSCALE()()) {
        // As FEXCore's ContextImpl: the counter scaled up to at least 1 GHz.
        while (frequency && (frequency << tsc_shift) < 1'000'000'000) {
            ++tsc_shift;
        }
    }
    stubs = static_cast<unsigned char*>(map(StubBytes, PROT_READ | PROT_WRITE));
    if (!stubs) {
        Fatal("cannot allocate host function stubs");
    }
    std::memset(stubs, 0xcc, StubBytes);
    stubs[0] = 0x0f;
    stubs[1] = 0x3e;
    callback_ret = reinterpret_cast<uintptr_t>(stubs);
    stub_count = 1;
    guest_cpu_code(reinterpret_cast<uintptr_t>(stubs), StubBytes);
    std::printf("Guest CPU: FEXCore JIT (x86-64 guest on this host), TSC x%u\n", 1u << tsc_shift);
}

void guest_cpu_code(uintptr_t base, size_t size) {
    if (!size) return;
    std::unique_lock lock(code_lock);
    for (const auto& [b, s] : code_ranges) {
        if (base >= b && base + size <= b + s) return; // already covered
    }
    code_ranges.emplace_back(base, size);
}

GuestFiberCpuState* guest_cpu_fiber_create(void) {
    return new GuestFiberCpuState {};
}

void guest_cpu_fiber_save(GuestFiberCpuState* target) {
    if (target && NativeFibers()) {
        NativeFiberBind(target);
        if (!self || !self->depth) return;
    }
    if (!target || !self || !self->depth) Fatal("fiber save outside a guest callback");
    auto& state = self->thread->CurrentFrame->State;
    std::memcpy(&target->state, &state, sizeof(state));
    // A guest call to our host HLE enters through an x86 syscall stub.
    // The continuation starts at the stub's RET, not its SYSCALL.
    target->state.rip += 2;
    target->state.gregs[FEXCore::X86State::REG_RAX] = 0;
}

void guest_cpu_fiber_entry(GuestFiberCpuState* target, uintptr_t entry, uintptr_t stack_top,
                           uint64_t arg0, uint64_t arg1, void* returned, int reset_fpu) {
    if (!target || !entry || !stack_top || !returned) Fatal("invalid guest fiber entry");
    if (NativeFibers()) {
        NativeFiberCreate(target, entry, stack_top, arg0, arg1, returned, reset_fpu);
        return;
    }
    guest_cpu_fiber_save(target);
    auto& state = target->state;
    const uintptr_t sp = (stack_top & ~uintptr_t(15)) - 8;
    *reinterpret_cast<uint64_t*>(sp) = guest_cpu_host_function(returned);
    state.gregs[FEXCore::X86State::REG_RSP] = sp;
    state.gregs[FEXCore::X86State::REG_RBP] = 0;
    state.gregs[FEXCore::X86State::REG_RDI] = arg0;
    state.gregs[FEXCore::X86State::REG_RSI] = arg1;
    state.gregs[FEXCore::X86State::REG_RAX] = 0;
    state.rip = entry;
    if (reset_fpu) {
        state.FCW = 0x037f;
        state.mxcsr = 0x9fc0;
    }
}

void guest_cpu_fiber_switch(GuestFiberCpuState* target, void (*release)(void*), void* previous) {
    if (!target || (!NativeFibers() && (!self || !self->depth))) Fatal("invalid fiber context switch");
    if (pending_fiber_switch) Fatal("nested fiber switch");
    pending_fiber_release = release;
    pending_fiber_previous = previous;
    pending_fiber_switch = target;
}

void guest_cpu_fiber_dispose(GuestFiberCpuState* target) {
    if (target && target->coro) NativeFiberDispose(target->coro);
    delete target;
}

uint64_t guest_cpu_fiber_frame_pointer(const GuestFiberCpuState* state) {
    if (state && state->coro) return NativeFiberRbp(state->coro);
    return state ? state->state.gregs[FEXCore::X86State::REG_RBP] : 0;
}


uintptr_t guest_cpu_host_function(void* fn) {
    {
        // A guest code address (or one of our stubs) is already callable by the guest:
        // wrapping it as a host function would make the host jump into x86 code.
        const auto addr = reinterpret_cast<uintptr_t>(fn);
        std::shared_lock lock(code_lock);
        for (const auto& [base, size] : code_ranges) {
            if (addr - base < size) {
                static std::atomic<int> reported{0};
                if (reported.fetch_add(1) < 4) {
                    std::fprintf(stderr, "guest_cpu: guest address %#lx passed as host function\n",
                                 static_cast<unsigned long>(addr));
                    void* frames[32];
                    backtrace_symbols_fd(frames, backtrace(frames, 32), 2);
                }
                return addr;
            }
        }
    }
    std::lock_guard lock(stub_lock);
    if (auto found = stub_of.find(fn); found != stub_of.end()) {
        return found->second;
    }
    const size_t index = stub_count.load(std::memory_order_relaxed);
    if (index >= StubBytes / StubSize) {
        Fatal("too many host functions");
    }
    unsigned char* stub = stubs + index * StubSize;
    static constexpr unsigned char code[] = {0x49, 0x89, 0xca, 0x0f, 0x05, 0xc3}; // mov r10, rcx; syscall; ret
    stub_functions[index] = fn;
    std::memcpy(stub, code, sizeof(code));
    stub_count.store(index + 1, std::memory_order_release);
    const auto address = reinterpret_cast<uintptr_t>(stub);
    stub_of.emplace(fn, address);
    return address;
}

uintptr_t guest_cpu_quick_host_function(void* fn) {
    const uintptr_t address = guest_cpu_host_function(fn);
    if (const uint64_t offset = address - reinterpret_cast<uintptr_t>(stubs); offset < StubBytes) {
        stub_is_quick[offset / StubSize] = true;
    }
    return address;
}

void guest_cpu_set_quick_calls(const int* number) {
    quick_calls = number;
}

// The guest runs with denormals off (MXCSR 0x9fc0). FEX only sets FPCR where guest code executes
// ldmxcsr, and translated code not at all: set it at every entry. Without it TLOU Part II divides
// by a denormal in a shape cast and loops forever on infinities.
// SHADPS4_GUEST_FPCR=0: leave the host's mode alone.
static uint64_t GuestFpcr(uint32_t mxcsr) {
    static constexpr uint64_t rounding[4] = {0, 2, 1, 3}; // nearest, down, up, to zero
    return (mxcsr & 0x8040 ? 1ull << 24 : 0) | rounding[(mxcsr >> 13) & 3] << 22;
}
static uint64_t ApplyGuestFpcr(uint32_t mxcsr) {
    static const bool enabled = [] {
        const char* e = std::getenv("SHADPS4_GUEST_FPCR");
        return !(e && e[0] == '0');
    }();
    uint64_t old;
    asm volatile("mrs %0, fpcr" : "=r"(old));
    const uint64_t wanted = GuestFpcr(mxcsr);
    if (enabled && old != wanted) {
        asm volatile("msr fpcr, %0" ::"r"(wanted));
    }
    return old;
}

uint64_t guest_cpu_call(uintptr_t fn, unsigned count, const uint64_t* args) {
    return guest_cpu_call_ex(fn, count, args, 0, nullptr, nullptr);
}

static void* NativeLookupFn(uintptr_t fn);
static uint64_t CallNativeFn(void* f, unsigned count, const uint64_t* args, unsigned vec_count,
                             const __uint128_t* vecs, __uint128_t* vec_result);

uint64_t guest_cpu_call_ex(uintptr_t fn, unsigned count, const uint64_t* args, unsigned vec_count,
                           const __uint128_t* vecs, __uint128_t* vec_result) {
    if (vec_count > 8) {
        Fatal("too many vector arguments for a guest call", vec_count);
    }
    if (auto native_fn = NativeLookupFn(fn)) {
        return CallNativeFn(native_fn, count, args, vec_count, vecs, vec_result);
    }
    using namespace FEXCore::X86State;
    static constexpr int arg_regs[6] = {REG_RDI, REG_RSI, REG_RDX, REG_RCX, REG_R8, REG_R9};
    GuestThread* t = Current();
    auto& s = t->thread->CurrentFrame->State;
    uint64_t saved[16];
    std::memcpy(saved, s.gregs, sizeof(saved));
    __uint128_t saved_xmm[8];
    for (unsigned i = 0; i < 8; ++i) {
        std::memcpy(&saved_xmm[i], Xmm(s, i), sizeof(saved_xmm[i]));
    }
    for (unsigned i = 0; i < vec_count; ++i) {
        std::memcpy(Xmm(s, i), &vecs[i], sizeof(vecs[i]));
    }
    const uint64_t saved_rip = s.rip;
    uintptr_t sp;
    if (t->depth) {
        sp = s.gregs[REG_RSP] - 128; // below the red zone of the guest code that called the host
    } else {
        if (!t->stack_top) {
            auto* stack = static_cast<unsigned char*>(low_map(DefaultStack, PROT_READ | PROT_WRITE));
            if (!stack) {
                Fatal("cannot allocate a guest stack");
            }
            t->stack_top = reinterpret_cast<uintptr_t>(stack) + DefaultStack;
        }
        sp = t->stack_top - StackHeadroom;
    }
    const unsigned stack_args = count > 6 ? count - 6 : 0;
    sp = (sp - stack_args * 8) & ~uintptr_t(15);
    for (unsigned i = 0; i < stack_args; ++i) {
        reinterpret_cast<uint64_t*>(sp)[i] = args[6 + i];
    }
    // HandleCallback pushes its return trampoline at RSP - 16: the callee finds its return
    // address at sp - 8 and its stack arguments from sp, as after a call.
    s.gregs[REG_RSP] = sp + 8;
    for (unsigned i = 0; i < count && i < 6; ++i) {
        s.gregs[arg_regs[i]] = args[i];
    }
    s.gregs[REG_RAX] = 0;
    ++t->depth;
    ApplyGuestFpcr(t->thread->CurrentFrame->State.mxcsr);
    ctx->HandleCallback(t->thread, fn);
    --t->depth;
    const uint64_t result = s.gregs[REG_RAX];
    if (vec_result) {
        std::memcpy(vec_result, Xmm(s, 0), sizeof(*vec_result));
    }
    std::memcpy(s.gregs, saved, sizeof(saved));
    for (unsigned i = 0; i < 8; ++i) {
        std::memcpy(Xmm(s, i), &saved_xmm[i], sizeof(saved_xmm[i]));
    }
    s.rip = saved_rip;
    return result;
}

void guest_cpu_thread_stack(void* top, size_t size) {
    (void)size;
    Current()->stack_top = reinterpret_cast<uintptr_t>(top) & ~uintptr_t(15);
}

void guest_cpu_set_fp_control(uint32_t mxcsr, uint16_t fcw) {
    auto& s = Current()->thread->CurrentFrame->State;
    s.mxcsr = mxcsr;
    s.FCW = fcw;
    ApplyGuestFpcr(mxcsr); // host functions too, as on x86
}

void guest_cpu_set_gs(void* base) {
    auto& s = Current()->thread->CurrentFrame->State;
    s.gs_cached = reinterpret_cast<uint64_t>(base);
    s.fs_cached = reinterpret_cast<uint64_t>(base);
}

void guest_cpu_abandon(void) {
    if (self) {
        self->depth = 0;
    }
}

void guest_cpu_thread_end(void) {
    GuestThread* t = self;
    if (!t) {
        return;
    }
    {
        std::lock_guard lock(threads_lock);
        std::erase(threads, t);
    }
    self = nullptr;
    ctx->DestroyThread(t->thread);
    munmap(reinterpret_cast<void*>(t->callret_alloc), CallRetAlloc);
    delete t;
}

uintptr_t guest_cpu_return_address(uintptr_t native) {
    (void)native;
    if (!self || !self->depth) {
        return 0;
    }
    return ReadGuest(self->thread->CurrentFrame->State.gregs[FEXCore::X86State::REG_RSP]);
}

uintptr_t guest_cpu_stack_pointer(void) {
    return self && self->depth ? self->thread->CurrentFrame->State.gregs[FEXCore::X86State::REG_RSP] : 0;
}

int guest_cpu_signal_regs(const void* ucontext, GuestRegs* regs) {
    const auto& m = static_cast<const ucontext_t*>(ucontext)->uc_mcontext;
    GuestThread* t = self;
    if (t) {
        const auto& s = t->thread->CurrentFrame->State;
        if (ctx->IsAddressInCodeBuffer(t->thread, m.pc)) {
            std::memcpy(regs->gpr, s.gregs, sizeof(regs->gpr));
            const auto& config = delegator.GetConfig();
            for (unsigned i = 0; i < config.SRAGPRCount; ++i) {
                regs->gpr[i] = m.regs[config.SRAGPRMapping[i]];
            }
            regs->rip = ctx->RestoreRIPFromHostPC(t->thread, m.pc);
            return GUEST_CPU_IN_GUEST;
        }
        if (t->depth) {
            std::memcpy(regs->gpr, s.gregs, sizeof(regs->gpr));
            regs->rip = ReadGuest(s.gregs[FEXCore::X86State::REG_RSP]);
            return GUEST_CPU_IN_HOST_CALL;
        }
    }
    std::memset(regs, 0, sizeof(*regs));
    regs->rip = m.pc;
    regs->gpr[GUEST_RSP] = m.sp;
    return 0;
}

uintptr_t guest_cpu_host_pc(const void* ucontext) {
    return static_cast<const ucontext_t*>(ucontext)->uc_mcontext.pc;
}

static bool MakeAccessPlain(uintptr_t pc);

int guest_cpu_handle_fault(int sig, siginfo_t* info, void* ucontext) {
    if (sig == SIGBUS && info->si_code == BUS_ADRALN &&
        MakeAccessPlain(static_cast<ucontext_t*>(ucontext)->uc_mcontext.pc)) {
        return 1;
    }
    GuestThread* t = self;
    if (!t) {
        return 0;
    }
    auto* uc = static_cast<ucontext_t*>(ucontext);
    auto& m = uc->uc_mcontext;
    const auto address = reinterpret_cast<uintptr_t>(info->si_addr);
    InternalThreadState* thread = t->thread;
    if (sig == SIGSEGV) {
        // Call-return stack overflow or underflow: the stack is only a prediction, start it again.
        if (address - t->callret_alloc < CallRetAlloc) {
            m.regs[25] = DefaultCallRet(t);
            return 1;
        }
        // The JIT's code buffer filled up while compiling: FEXCore restarts the compilation.
        if (thread->JITGuardPage && address - thread->JITGuardPage < FEXCore::Utils::FEX_PAGE_SIZE) {
            FpsimdRecord* fp = Fpsimd(uc);
            if (!fp) {
                return 0;
            }
            FEXCore::UncheckedLongJump::ManuallyLoadJumpBuf(thread->RestartJump, thread->JITGuardOverflowArgument, reinterpret_cast<uint64_t*>(m.regs), fp->v,
                                                            reinterpret_cast<uint64_t*>(&m.pc));
            return 1;
        }
    }
    // Unaligned atomics of guest code (x86 allows them): FEXCore rewrites the access.
    if (sig == SIGBUS && info->si_code == BUS_ADRALN && ctx->IsAddressInCodeBuffer(thread, m.pc)) {
        if (const auto skip = FEXCore::ArchHelpers::Arm64::HandleUnalignedAccess(thread, unaligned_type, m.pc,
                                                                                   reinterpret_cast<uint64_t*>(m.regs))) {
            m.pc += *skip;
            return 1;
        }
    }
    return 0;
}

int guest_cpu_hook(uintptr_t address, size_t size, GuestHook hook) {
    if (size < 2) {
        return 0;
    }
    const size_t index = hook_count.load(std::memory_order_relaxed);
    if (index >= hooks.size()) {
        return 0;
    }
    const long page_size = sysconf(_SC_PAGESIZE);
    auto* page = reinterpret_cast<void*>(address & ~uintptr_t(page_size - 1));
    const size_t span = address + 2 - reinterpret_cast<uintptr_t>(page);
    if (mprotect(page, span, PROT_READ | PROT_WRITE | PROT_EXEC) != 0) {
        return 0;
    }
    hooks[index] = {address, hook};
    hook_count.store(index + 1, std::memory_order_release);
    auto* code = reinterpret_cast<unsigned char*>(address);
    code[0] = 0x0f; // syscall
    code[1] = 0x05;
    mprotect(page, span, PROT_READ | PROT_EXEC);
    InvalidateCode(address, size);
    return 1;
}

uint64_t guest_cpu_tsc(void) {
    uint64_t value;
    asm volatile("mrs %0, cntvct_el0" : "=r"(value));
    return value << tsc_shift;
}

uint64_t guest_cpu_tsc_frequency(void) {
    uint64_t frequency;
    asm volatile("mrs %0, cntfrq_el0" : "=r"(frequency));
    return frequency << tsc_shift;
}
} // extern "C"

// ---------------------------------------------------------------------------------------------
// Ahead-of-time translated guest code (RecompileX `rx`). A translated function F(ctx) runs the
// x86-64 function natively on a GuestContext: guest memory is addressed directly (guest
// addresses are host addresses), the caller pushes the return address on the guest stack and
// the callee pops it, as x86 call/ret do. Calls to targets without a translation go through
// rx::Dispatch: host stubs run the host function, other guest code runs on the JIT.
// ---------------------------------------------------------------------------------------------
#include <dlfcn.h>
#include <link.h>
#include <algorithm>
#include "rx/Runtime.hpp"
#include "plain_access.h"

namespace {

struct NativeModule {
    rx::GuestFunction (*lookup)(std::uint64_t);
    uintptr_t code_begin, code_end; // the translated code itself
};
// The game and its libraries. Only grows, and is read without a lock.
std::array<NativeModule, 8> native_modules;
std::atomic<unsigned> native_module_count{0};
std::atomic<bool> native_enabled{false};

void AddNativeModule(rx::GuestFunction (*lookup)(std::uint64_t)) {
    static std::mutex mutex;
    std::scoped_lock lock{mutex};
    const unsigned count = native_module_count.load(std::memory_order_relaxed);
    if (count == native_modules.size()) {
        Fatal("too many translated modules");
    }
    NativeModule module{lookup, 0, 0};
    dl_iterate_phdr(
        [](dl_phdr_info* info, size_t, void* data) {
            auto& m = *static_cast<NativeModule*>(data);
            const auto code = reinterpret_cast<uintptr_t>(m.lookup);
            for (int i = 0; i < info->dlpi_phnum; ++i) {
                const auto& segment = info->dlpi_phdr[i];
                const uintptr_t begin = info->dlpi_addr + segment.p_vaddr;
                if (segment.p_type == PT_LOAD && code >= begin && code < begin + segment.p_memsz) {
                    m.code_begin = begin;
                    m.code_end = begin + segment.p_memsz;
                    return 1;
                }
            }
            return 0;
        },
        &module);
    native_modules[count] = module;
    native_module_count.store(count + 1, std::memory_order_release);
}

struct NativeThread {
    rx::GuestContext* ctx = nullptr;
    unsigned depth = 0;
};
QUICK_TLS thread_local NativeThread native;

// Thread-local state read anew after a call that may switch fibers (and so OS threads).
__attribute__((noinline)) void NativeDepthAdd(int delta) {
    native.depth += delta;
}

rx::GuestContext* NativeContext() {
    if (!native.ctx) {
        native.ctx = new rx::GuestContext{};
        native.ctx->mxcsr = 0x9fc0;
        native.ctx->x87Control = 0x037f;
    }
    return native.ctx;
}

rx::GuestFunction NativeLookup(uint64_t address) {
    if (!native_enabled.load(std::memory_order_acquire)) {
        return nullptr;
    }
    const unsigned count = native_module_count.load(std::memory_order_acquire);
    for (unsigned i = 0; i < count; ++i) {
        if (auto f = native_modules[i].lookup(address)) {
            return f;
        }
    }
    return nullptr;
}

// For translated code at `caller` that found nothing in its own module: a function of another one.
// (A function left to the JIT asks for its own address: it must not get itself back.)
rx::GuestFunction OtherModuleLookup(uint64_t address, const void* caller) {
    const auto from = reinterpret_cast<uintptr_t>(caller);
    const unsigned count = native_module_count.load(std::memory_order_acquire);
    if (count < 2 || !native_enabled.load(std::memory_order_acquire)) {
        return nullptr;
    }
    for (unsigned i = 0; i < count; ++i) {
        const auto& m = native_modules[i];
        if (from >= m.code_begin && from < m.code_end) {
            continue;
        }
        if (auto f = m.lookup(address)) {
            return f;
        }
    }
    return nullptr;
}

// FEX state <-> native context (registers, vectors, fp control, segment bases).
void StateToContext(const CPUState& s, rx::GuestContext* c) {
    std::memcpy(c->gpr, s.gregs, sizeof(c->gpr));
    for (unsigned i = 0; i < 16; ++i) {
        std::memcpy(c->vector[i], Xmm(const_cast<CPUState&>(s), i), wide_xmm ? 32 : 16);
    }
    c->mxcsr = s.mxcsr;
    c->x87Control = s.FCW;
    c->fsBase = s.fs_cached;
    c->gsBase = s.gs_cached;
}
void ContextToState(const rx::GuestContext* c, CPUState& s) {
    std::memcpy(s.gregs, c->gpr, sizeof(c->gpr));
    for (unsigned i = 0; i < 16; ++i) {
        std::memcpy(Xmm(s, i), c->vector[i], wide_xmm ? 32 : 16);
    }
    s.mxcsr = c->mxcsr;
    s.FCW = c->x87Control;
    s.fs_cached = c->fsBase;
    s.gs_cached = c->gsBase;
}

// Runs guest code at `target` on the JIT for a translated caller that has just pushed its return
// address at ctx rsp; returns with that address popped, like the native callee would.
void RunOnJit(rx::GuestContext* c, uint64_t target) {
    GuestThread* t = Current();
    auto& s = t->thread->CurrentFrame->State;
    // An outer JIT frame may be suspended in a host call: keep its state (as the fiber code does).
    alignas(alignof(CPUState)) unsigned char saved[sizeof(CPUState)];
    std::memcpy(saved, &s, sizeof(CPUState));
    const uint64_t rsp = c->gpr[rx::Rsp];
    const uint64_t return_address = *reinterpret_cast<uint64_t*>(rsp);
    static const bool trace = std::getenv("SHADPS4_RX_TRACE") != nullptr;
    if (trace) {
        std::fprintf(stderr, "rx: jit %#llx rsp %#llx ret %#llx rbp %#llx\n", (unsigned long long)target,
                     (unsigned long long)rsp, (unsigned long long)return_address,
                     (unsigned long long)c->gpr[rx::Rbp]);
    }
    ContextToState(c, s);
    // ExecuteJITCallback lowers RSP by 16 and stores its return trampoline there: the trampoline
    // takes the slot of the caller's return address, so the callee sees the same stack.
    s.gregs[FEXCore::X86State::REG_RSP] = rsp + 16;
    ++t->depth;
    ApplyGuestFpcr(c->mxcsr);
    ctx->HandleCallback(t->thread, target);
    --t->depth;
    StateToContext(s, c);
    ApplyGuestFpcr(c->mxcsr);
    // The callee returned through FEX's trampoline, which leaves RSP one slot higher than a plain
    // `ret` would: put it where the translated caller expects it (return address popped).
    c->gpr[rx::Rsp] = rsp + 8;
    *reinterpret_cast<uint64_t*>(rsp) = return_address;
    std::memcpy(&s, saved, sizeof(CPUState));
}

// rx::Dispatch target for untranslated guest code: HostLookup leaves the address in ctx->rip.
// SHADPS4_JIT_CALLS=1: lists every 10 s which code without a translation is called most.
void CountJitCall(uint64_t target) {
    static std::mutex mutex;
    static std::unordered_map<uint64_t, uint64_t> calls;
    static auto last = std::chrono::steady_clock::now();
    std::scoped_lock lock{mutex};
    if (++calls[target] == 1) {
        std::fprintf(stderr, "Guest CPU: %#llx has no translation\n", (unsigned long long)target);
    }
    const auto now = std::chrono::steady_clock::now();
    if (now - last < std::chrono::seconds(10)) {
        return;
    }
    last = now;
    std::vector<std::pair<uint64_t, uint64_t>> top;
    for (const auto& [address, count] : calls) {
        top.emplace_back(count, address);
    }
    std::sort(top.rbegin(), top.rend());
    std::string line = "Guest CPU: calls without a translation:";
    for (size_t i = 0; i < top.size() && i < 90; ++i) {
        char text[64];
        std::snprintf(text, sizeof(text), " %#llx x%llu", (unsigned long long)top[i].second,
                      (unsigned long long)top[i].first);
        line += text;
    }
    std::fprintf(stderr, "%s\n", line.c_str());
}

void JitCall(rx::GuestContext* c) {
    static const bool count = std::getenv("SHADPS4_JIT_CALLS") != nullptr;
    if (count) {
        CountJitCall(c->rip);
    }
    RunOnJit(c, c->rip);
}

// rx::Dispatch target for host stubs: HostLookup leaves the stub address in ctx->rip.
void NativeHostCall(rx::GuestContext* c) {
    const uint64_t offset = c->rip - reinterpret_cast<uintptr_t>(stubs);
    void* fn = stub_functions[offset / StubSize];
    if (!fn) {
        Fatal("native call of an unregistered host stub", c->rip);
    }
    HostArgs args;
    args.x[0] = c->gpr[rx::Rdi];
    args.x[1] = c->gpr[rx::Rsi];
    args.x[2] = c->gpr[rx::Rdx];
    args.x[3] = c->gpr[rx::Rcx];
    args.x[4] = c->gpr[rx::R8];
    args.x[5] = c->gpr[rx::R9];
    const auto* stack = reinterpret_cast<const uint64_t*>(c->gpr[rx::Rsp] + 8);
    args.x[6] = stack[0];
    args.x[7] = stack[1];
    args.stack_count = HostStackSlots - 2;
    args.stack = stack + 2;
    for (unsigned i = 0; i < 8; ++i) {
        std::memcpy(&args.v[i], c->vector[i], sizeof(args.v[i]));
    }
    HostResult result;
    guestcpu_host_call(fn, &args, &result);
    c->gpr[rx::Rax] = result.x[0];
    c->gpr[rx::Rdx] = result.x[1];
    std::memcpy(c->vector[0], &result.v[0], 16);
    std::memcpy(c->vector[1], &result.v[1], 16);
    c->gpr[rx::Rsp] += 8; // the stub's ret
    // libSceFiber asked to continue another fiber: this one resumes here later, maybe on another
    // thread, with its results already in its context.
    if (pending_fiber_switch) {
        NativeFiberSwitch();
    }
}

// The same for functions with integer arguments in registers only (guest_cpu_quick_host_function).
void NativeQuickCall(rx::GuestContext* c) {
    using Quick = uint64_t (*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
    const auto fn = reinterpret_cast<Quick>(
        stub_functions[(c->rip - reinterpret_cast<uintptr_t>(stubs)) / StubSize]);
    c->gpr[rx::Rax] = fn(c->gpr[rx::Rdi], c->gpr[rx::Rsi], c->gpr[rx::Rdx], c->gpr[rx::Rcx],
                         c->gpr[rx::R8], c->gpr[rx::R9]);
    c->gpr[rx::Rsp] += 8; // the stub's ret
}

// guest_cpu_call_ex for a translated function.
uint64_t CallNative(rx::GuestFunction f, unsigned count, const uint64_t* args, unsigned vec_count,
                    const __uint128_t* vecs, __uint128_t* vec_result) {
    static constexpr int arg_regs[6] = {rx::Rdi, rx::Rsi, rx::Rdx, rx::Rcx, rx::R8, rx::R9};
    GuestThread* t = Current();
    rx::GuestContext* c = NativeContext();
    // A host function called from translated code may call the guest again: keep the outer
    // registers (the translated caller reloads some of them from the context afterwards).
    const rx::GuestContext saved = *c;
    uintptr_t sp;
    if (native.depth || t->depth) {
        const auto& s = t->thread->CurrentFrame->State;
        const uint64_t outer = native.depth ? c->gpr[rx::Rsp] : s.gregs[FEXCore::X86State::REG_RSP];
        sp = outer - 128; // below the red zone of the guest code that called the host
    } else {
        if (!t->stack_top) {
            auto* stack = static_cast<unsigned char*>(low_map(DefaultStack, PROT_READ | PROT_WRITE));
            if (!stack) {
                Fatal("cannot allocate a guest stack");
            }
            t->stack_top = reinterpret_cast<uintptr_t>(stack) + DefaultStack;
        }
        sp = t->stack_top - StackHeadroom;
    }
    if (!native.depth) {
        // Segment bases and fp control live in the JIT state (tls.cpp, thread.cpp set them there).
        const auto& s = t->thread->CurrentFrame->State;
        c->fsBase = s.fs_cached;
        c->gsBase = s.gs_cached;
        c->mxcsr = s.mxcsr;
        c->x87Control = s.FCW;
    }
    const unsigned stack_args = count > 6 ? count - 6 : 0;
    sp = (sp - stack_args * 8) & ~uintptr_t(15);
    for (unsigned i = 0; i < stack_args; ++i) {
        reinterpret_cast<uint64_t*>(sp)[i] = args[6 + i];
    }
    sp -= 8;
    *reinterpret_cast<uint64_t*>(sp) = callback_ret; // never jumped to: the callee returns in C++
    static const bool trace = std::getenv("SHADPS4_RX_TRACE") != nullptr;
    if (trace) {
        std::fprintf(stderr, "rx: native call rsp %#llx depth %d/%d\n", (unsigned long long)sp,
                     native.depth, t->depth);
    }
    c->gpr[rx::Rsp] = sp;
    for (unsigned i = 0; i < count && i < 6; ++i) {
        c->gpr[arg_regs[i]] = args[i];
    }
    c->gpr[rx::Rax] = 0;
    for (unsigned i = 0; i < vec_count; ++i) {
        std::memcpy(c->vector[i], &vecs[i], 16);
    }
    NativeDepthAdd(1);
    ApplyGuestFpcr(c->mxcsr);
    f(c);
    NativeDepthAdd(-1); // a fiber switch inside f may have moved this frame to another thread
    const uint64_t result = c->gpr[rx::Rax];
    if (vec_result) {
        std::memcpy(vec_result, c->vector[0], sizeof(*vec_result));
    }
    *c = saved;
    return result;
}

} // namespace

// ---- Native fibers ---------------------------------------------------------------------------
// The ND engine runs its jobs in fibers (sceFiberRun/Switch/ReturnToThread) and resumes them on any
// worker thread. Translated frames live on the host stack and keep their GuestContext pointer in
// registers, so each fiber gets its own host stack and context; a switch saves the AArch64
// callee-saved registers and moves to the other stack. Code after a switch reads thread-locals anew.
struct NativeCoro {
    rx::GuestContext ctx{};
    rx::GuestContext* context = nullptr;
    uint64_t host_sp = 0;
    void* stack = nullptr;
    unsigned depth = 0;
    unsigned jit_base = 0;
    bool root = false;
    bool started = false;
    bool reset_fpu = false;
    uint64_t entry = 0, stack_top = 0, arg0 = 0, arg1 = 0;
    void* returned = nullptr;
};

namespace {
constexpr size_t FiberHostStack = 8u << 20; // reserved, committed on use
constexpr size_t CoroFrame = 176;           // x19-x30, d8-d15
thread_local NativeCoro* current_coro = nullptr;
thread_local void (*post_release)(void*) = nullptr;
thread_local void* post_previous = nullptr;
} // namespace

extern "C" void rx_coro_switch(uint64_t* save_sp, uint64_t new_sp);
extern "C" void rx_coro_trampoline();
asm(R"(
.text
.p2align 4
.globl rx_coro_switch
.hidden rx_coro_switch
.type rx_coro_switch, %function
rx_coro_switch:
    sub sp, sp, #176
    stp x19, x20, [sp, #0]
    stp x21, x22, [sp, #16]
    stp x23, x24, [sp, #32]
    stp x25, x26, [sp, #48]
    stp x27, x28, [sp, #64]
    stp x29, x30, [sp, #80]
    stp d8, d9, [sp, #96]
    stp d10, d11, [sp, #112]
    stp d12, d13, [sp, #128]
    stp d14, d15, [sp, #144]
    mov x9, sp
    str x9, [x0]
    mov sp, x1
    ldp x19, x20, [sp, #0]
    ldp x21, x22, [sp, #16]
    ldp x23, x24, [sp, #32]
    ldp x25, x26, [sp, #48]
    ldp x27, x28, [sp, #64]
    ldp x29, x30, [sp, #80]
    ldp d8, d9, [sp, #96]
    ldp d10, d11, [sp, #112]
    ldp d12, d13, [sp, #128]
    ldp d14, d15, [sp, #144]
    add sp, sp, #176
    ret
.size rx_coro_switch, .-rx_coro_switch
.p2align 4
.globl rx_coro_trampoline
.hidden rx_coro_trampoline
.type rx_coro_trampoline, %function
rx_coro_trampoline:
    mov x0, x19
    bl rx_coro_main
    brk #1
.size rx_coro_trampoline, .-rx_coro_trampoline
)");

// Entry of a translated function sent back to the JIT: x0 = context, x17 = guest address.
extern "C" void rx_skip_to_jit_c(rx::GuestContext* c, uint64_t target) {
    RunOnJit(c, target);
}
extern "C" void rx_skip_to_jit();
asm(R"(
.text
.p2align 4
.globl rx_skip_to_jit
.hidden rx_skip_to_jit
.type rx_skip_to_jit, %function
rx_skip_to_jit:
    mov x1, x17
    b rx_skip_to_jit_c
.size rx_skip_to_jit, .-rx_skip_to_jit
)");

bool NativeFibers() {
    return native_enabled.load(std::memory_order_relaxed) && native_module_count.load(std::memory_order_relaxed) != 0;
}

__attribute__((noinline)) static NativeCoro* CurrentCoro() {
    if (!current_coro) {
        auto* root = new NativeCoro;
        root->root = true;
        root->started = true;
        root->context = NativeContext();
        current_coro = root;
    }
    return current_coro;
}

static void DestroyCoro(NativeCoro* co) {
    if (!co || co->root || co == current_coro) return;
    if (co->stack) munmap(co->stack, FiberHostStack);
    delete co;
}

void NativeFiberBind(GuestFiberCpuState* target) {
    NativeCoro* co = CurrentCoro();
    if (target->coro && target->coro != co && !target->coro->started) DestroyCoro(target->coro);
    target->coro = co;
}

void NativeFiberCreate(GuestFiberCpuState* target, uintptr_t entry, uintptr_t stack_top, uint64_t arg0,
                       uint64_t arg1, void* returned, int reset_fpu) {
    NativeCoro* co = target->coro;
    if (co && (co->root || co == current_coro || co->started)) {
        if (co != current_coro) DestroyCoro(co);
        co = nullptr;
    }
    if (!co) {
        co = new NativeCoro;
        target->coro = co;
    }
    if (!co->stack) {
        void* stack = mmap(nullptr, FiberHostStack, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_STACK, -1, 0);
        if (stack == MAP_FAILED) Fatal("cannot allocate a fiber host stack");
        mprotect(stack, 4096, PROT_NONE); // guard page
        co->stack = stack;
    }
    co->context = &co->ctx;
    const rx::GuestContext* creator = NativeContext();
    co->ctx = rx::GuestContext{};
    co->ctx.mxcsr = creator->mxcsr;
    co->ctx.x87Control = creator->x87Control;
    co->entry = entry;
    co->stack_top = stack_top;
    co->arg0 = arg0;
    co->arg1 = arg1;
    co->returned = returned;
    co->reset_fpu = reset_fpu != 0;
    co->started = false;
    co->depth = 1;
    const uintptr_t top = (reinterpret_cast<uintptr_t>(co->stack) + FiberHostStack) & ~uintptr_t(15);
    auto* frame = reinterpret_cast<uint64_t*>(top - CoroFrame);
    std::memset(frame, 0, CoroFrame);
    frame[0] = reinterpret_cast<uint64_t>(co);                  // x19
    frame[11] = reinterpret_cast<uint64_t>(&rx_coro_trampoline); // x30
    co->host_sp = reinterpret_cast<uint64_t>(frame);
}

// Runs first on the destination side of every switch (maybe on another OS thread).
__attribute__((noinline)) static void NativeAfterSwitch() {
    NativeCoro* co = current_coro;
    if (!co->root) {
        const auto& s = Current()->thread->CurrentFrame->State;
        co->context->fsBase = s.fs_cached; // TLS belongs to the thread, not the fiber
        co->context->gsBase = s.gs_cached;
    }
    ApplyGuestFpcr(co->context->mxcsr);
    auto release = post_release;
    void* previous = post_previous;
    post_release = nullptr;
    post_previous = nullptr;
    if (release) release(previous);
}

__attribute__((noinline)) void NativeFiberSwitch() {
    GuestFiberCpuState* dest = pending_fiber_switch;
    auto release = pending_fiber_release;
    void* previous = pending_fiber_previous;
    pending_fiber_switch = nullptr;
    pending_fiber_release = nullptr;
    pending_fiber_previous = nullptr;
    NativeCoro* from = CurrentCoro();
    NativeCoro* to = dest ? dest->coro : nullptr;
    if (!to) Fatal("fiber switch to a state without a native coroutine");
    if (to == from) {
        if (release) release(previous);
        return;
    }
    GuestThread* t = Current();
    if (!from->root && t->depth != from->jit_base) {
        Fatal("fiber suspended with JIT frames on its stack", t->depth, from->jit_base);
    }
    from->depth = native.depth;
    post_release = release;
    post_previous = previous;
    current_coro = to;
    native.ctx = to->context;
    native.depth = to->depth;
    to->jit_base = t->depth;
    rx_coro_switch(&from->host_sp, to->host_sp);
    NativeAfterSwitch();
}

__attribute__((noinline)) static GuestFiberCpuState* PendingFiberSwitch() {
    return pending_fiber_switch;
}

extern "C" [[noreturn]] void rx_coro_main(NativeCoro* co) {
    NativeAfterSwitch();
    co->started = true;
    rx::GuestContext* c = co->context;
    const uintptr_t sp = (co->stack_top & ~uintptr_t(15)) - 8;
    *reinterpret_cast<uint64_t*>(sp) = guest_cpu_host_function(co->returned);
    c->gpr[rx::Rsp] = sp;
    c->gpr[rx::Rdi] = co->arg0;
    c->gpr[rx::Rsi] = co->arg1;
    if (co->reset_fpu) {
        c->mxcsr = 0x9fc0;
        c->x87Control = 0x037f;
        ApplyGuestFpcr(c->mxcsr);
    }
    if (auto f = NativeLookup(co->entry)) {
        f(c);
    } else {
        RunOnJit(c, co->entry);
    }
    // The entry returned instead of switching away: what the return stub does for the JIT.
    reinterpret_cast<void (*)()>(co->returned)();
    if (PendingFiberSwitch()) NativeFiberSwitch();
    Fatal("a native fiber returned and nothing was resumed");
}

void NativeFiberDispose(NativeCoro* coro) {
    DestroyCoro(coro);
}

uint64_t NativeFiberRbp(const NativeCoro* coro) {
    return coro->context ? coro->context->gpr[rx::Rbp] : 0;
}

// Runtime functions the translated code calls (declared in rx/Runtime.hpp, rx/Cpu.hpp).
#define RX_EXPORT __attribute__((visibility("default")))
namespace rx {
RX_EXPORT void RegisterGuestModule(GuestFunction (*lookup)(std::uint64_t), const std::uint64_t*) {
    AddNativeModule(lookup);
}
RX_EXPORT __attribute__((noinline)) GuestFunction HostLookup(std::uint64_t address) {
    const uint64_t offset = address - reinterpret_cast<uintptr_t>(stubs);
    if (offset < StubBytes && offset % StubSize == 0 && offset != 0) {
        NativeContext()->rip = address;
        return stub_is_quick[offset / StubSize] && *quick_calls != 0 ? &NativeQuickCall
                                                                     : &NativeHostCall;
    }
    if (auto function = OtherModuleLookup(address, __builtin_return_address(0))) {
        return function;
    }
    // Guest code without a translation (other modules, functions left to the JIT). RecompileX
    // declares UnknownTarget [[noreturn]], so the translated caller cannot continue after it:
    // answer here instead, with a function that runs the target on the JIT and returns.
    NativeContext()->rip = address;
    return &JitCall;
}
// Never reached: HostLookup answers every untranslated target, and fallback_patch.py makes the
// functions left to the JIT call HostLookup. (RecompileX declares this [[noreturn]], so clang drops
// the caller's code after it, even through inlining: returning from here is not possible.)
RX_EXPORT void UnknownTarget(GuestContext*, std::uint64_t, std::uint64_t target) {
    Fatal("UnknownTarget reached", target);
}
RX_EXPORT GuestContext* CurrentContext() {
    return NativeContext();
}
RX_EXPORT void Unimplemented(GuestContext* context, std::uint64_t address, const char* instruction) {
    std::fprintf(stderr, "STOP: translated code reached an untranslated instruction '%s' at %#llx (rsp %#llx)\n",
                 instruction, (unsigned long long)address, (unsigned long long)context->gpr[Rsp]);
    Fatal("untranslated instruction", address);
}
/// One of the game's own checks failed; its text is in the log just before. On a console the game
/// ends here, but the code behind the check is that for "go on" (recompiler/check_patch.py).
RX_EXPORT void GuestCheck(GuestContext* context, std::uint64_t address) {
    constexpr std::uint64_t Base = 0x400000;
    constexpr std::uint64_t SurfaceProbe = 0x1bf2f60, SurfaceProbeEnd = 0x1bf40a0;
    static std::mutex mutex;
    static std::unordered_map<std::uint64_t, std::uint64_t> times;
    std::scoped_lock lock{mutex};
    const auto count = ++times[address];
    if ((count & (count - 1)) != 0) { // the 1st, 2nd, 4th, 8th ... time
        return;
    }
    const auto place = address - Base;
    std::fprintf(stderr, "[check] the game's own check at %#llx failed (%llu times), it goes on\n",
                 (unsigned long long)place, (unsigned long long)count);
    if (place >= SurfaceProbe && place < SurfaceProbeEnd) {
        // The hit of the ray: place and direction in the world and in the object, and the object
        const auto* hit = reinterpret_cast<const std::uint8_t*>(context->gpr[12]);
        const auto real = [&](int offset) {
            float value;
            std::memcpy(&value, hit + offset, sizeof(value));
            return value;
        };
        const auto word = [&](int offset) {
            std::uint32_t value;
            std::memcpy(&value, hit + offset, sizeof(value));
            return value;
        };
        std::fprintf(stderr, "[check] hit:");
        for (const int offset : {0xf0, 0xfc, 0x12c, 0x138}) {
            std::fprintf(stderr, " (%g %g %g)", real(offset), real(offset + 4), real(offset + 8));
        }
        std::fprintf(stderr, ", object %#x %#x, %#x %#x; all:", word(0x180), word(0x184), word(0x178),
                     word(0x17c));
        for (int offset = 0; offset < 0x190; offset += 4) {
            std::fprintf(stderr, " %x", word(offset));
        }
        std::fprintf(stderr, "\n");
    }
}
RX_EXPORT void Trap(GuestContext* context, std::uint64_t address) {
    (void)context;
    Fatal("guest trap (int3/ud2) in translated code", address);
}
RX_EXPORT void DivideError(GuestContext* context, std::uint64_t address) {
    (void)context;
    Fatal("guest divide error in translated code", address);
}
RX_EXPORT std::uint64_t GuestReadTsc() {
    return guest_cpu_tsc();
}
RX_EXPORT std::uint64_t GuestXgetbv(std::uint32_t index) {
    return index == 0 ? 0x7 : 0; // x87, SSE and AVX state
}
// Same answers as the JIT gives, so translated and emulated code see one CPU.
RX_EXPORT std::array<std::uint32_t, 4> GuestCpuid(std::uint32_t leaf, std::uint32_t subleaf) {
    const auto r = ctx->RunCPUIDFunction(leaf, subleaf);
    return {r.eax, r.ebx, r.ecx, r.edx};
}
} // namespace rx

// SHADPS4_GAME_HEIGHT=<lines>: The Last of Us Part II (CUSA10249) draws its scene at this height
// instead of 1080 (the picture is scaled to the screen when shown). The game keeps the size in one place, for the
// modes of the PS4 Pro and for its own 900-line mode; two functions set it. Its fog code knows only
// 900, 1080, 1440 and 2160 lines (other heights end in a missing shader), so a different height
// takes the place of 900 there. Only constants of the translated code change, in this process only.
struct SceneSize {
    uint32_t width, height; // 0: the game's own
};
static SceneSize WantedSceneSize() {
    const char* text = std::getenv("SHADPS4_GAME_HEIGHT");
    const uint32_t height = text ? std::strtoul(text, nullptr, 10) & ~3u : 0;
    if (height < 360 || height >= 1080) return {};
    return {(height * 16 / 9) & ~7u, height};
}

static void SetSceneHeight(rx::GuestFunction (*lookup)(uint64_t), uint64_t module_base) {
    const auto [width, height] = WantedSceneSize();
    if (!height) return;

    const auto write = [](uint32_t* at, uint32_t value) {
        const uintptr_t page = reinterpret_cast<uintptr_t>(at) & ~uintptr_t(4095);
        if (mprotect(reinterpret_cast<void*>(page), 4096, PROT_READ | PROT_WRITE | PROT_EXEC)) return false;
        *at = value;
        __builtin___clear_cache(reinterpret_cast<char*>(at), reinterpret_cast<char*>(at + 1));
        return mprotect(reinterpret_cast<void*>(page), 4096, PROT_READ | PROT_EXEC) == 0;
    };
    // mov wN, #imm16 and cmp wN, #imm12
    const auto is_mov = [](uint32_t word, uint32_t value) { return (word & ~31u) == (0x52800000u | value << 5); };
    const auto is_cmp = [](uint32_t word, uint32_t value) { return (word & 0xfffffc1fu) == (0x7100001fu | value << 10); };
    const auto set_mov = [&](uint32_t* at, uint32_t value) { return write(at, 0x52800000u | value << 5 | (*at & 31u)); };
    const auto set_cmp = [&](uint32_t* at, uint32_t value) { return write(at, 0x7100001fu | value << 10 | (*at & 0x3e0u)); };

    int missing = 0;
    for (const auto& [elf, bytes] : {std::pair{0x1bfe40ull, 0x800ull}, std::pair{0x1913c60ull, 0x6000ull}}) {
        auto* code = reinterpret_cast<uint32_t*>(lookup(module_base + elf));
        bool done = false;
        for (size_t i = 0; code && !done && i + 1 < bytes / 4; ++i) {
            if (is_mov(code[i], 1920) && is_mov(code[i + 1], 1080)) {
                done = set_mov(code + i, width) && set_mov(code + i + 1, height);
            } else if (is_mov(code[i], 1080) && is_mov(code[i + 1], 1920)) {
                done = set_mov(code + i, height) && set_mov(code + i + 1, width);
            }
        }
        missing += !done;
    }
    if (height != 900) {
        struct Place {
            uint64_t elf;
            uint32_t bytes; // a little more than the translated function
            int count;
        };
        for (const Place& place : {Place{0x19b9760, 0x6000, 1}, Place{0x1b1bae0, 0x8000, 1}, Place{0x1b1cf10, 0x24000, 1},
                                   Place{0x1b221d0, 0x33000, 2}, Place{0x1b25fd0, 0xc000, 1}, Place{0x1b289a0, 0xe000, 2},
                                   Place{0x1b2b510, 0x5000, 1}, Place{0x1b75b50, 0x6d000, 1}, Place{0x1b8e260, 0x1a000, 1},
                                   Place{0x1c14420, 0x16000, 1}}) {
            auto* code = reinterpret_cast<uint32_t*>(lookup(module_base + place.elf));
            int left = place.count;
            for (size_t i = 0; code && left && i < place.bytes / 4; ++i) {
                if (is_cmp(code[i], 900)) {
                    left -= set_cmp(code + i, height);
                } else if (is_mov(code[i], 900)) {
                    left -= set_mov(code + i, height);
                }
            }
            missing += left;
        }
    }
    std::fprintf(stderr, "Guest CPU: scene size %ux%u%s\n", width, height, missing ? ", but some places were NOT FOUND" : "");
}

// Writes a jump to `to` over the first instructions of `from`.
static bool RedirectCode(void* from, void* to) {
    auto* fn = static_cast<uint32_t*>(from);
    const uintptr_t page = reinterpret_cast<uintptr_t>(fn) & ~uintptr_t(4095);
    const size_t span = (reinterpret_cast<uintptr_t>(fn) + 16 > page + 4096) ? 8192 : 4096;
    if (mprotect(reinterpret_cast<void*>(page), span, PROT_READ | PROT_WRITE | PROT_EXEC)) return false;
    fn[0] = 0x58000050; // ldr x16, #8
    fn[1] = 0xd61f0200; // br  x16
    const uint64_t target = reinterpret_cast<uint64_t>(to);
    std::memcpy(fn + 2, &target, 8);
    __builtin___clear_cache(reinterpret_cast<char*>(fn), reinterpret_cast<char*>(fn + 4));
    return mprotect(reinterpret_cast<void*>(page), span, PROT_READ | PROT_EXEC) == 0;
}

// An access of translated code that crosses 16 bytes: from now on without an order.
static uintptr_t hot_code_begin, hot_code_end; // see MoveHotCode
static bool MakeAccessPlain(uintptr_t pc) {
    const unsigned modules = native_module_count.load(std::memory_order_acquire);
    bool translated = false;
    for (unsigned i = 0; i < modules; ++i) {
        translated |= pc >= native_modules[i].code_begin && pc < native_modules[i].code_end;
    }
    if (!translated) return false;
    auto* const code = reinterpret_cast<uint32_t*>(pc);
    const uint32_t plain = PlainAccess(__atomic_load_n(code, __ATOMIC_RELAXED));
    if (!plain) {
        // Another thread was faster, or this memory allows no unaligned access at all.
        static thread_local uintptr_t last;
        static thread_local unsigned repeats;
        repeats = last == pc ? repeats + 1 : 0;
        last = pc;
        return repeats < 1000;
    }
    static std::atomic_flag busy;
    while (busy.test_and_set(std::memory_order_acquire)) {}
    void* const page = reinterpret_cast<void*>(pc & ~uintptr_t(4095));
    const bool writable = pc >= hot_code_begin && pc < hot_code_end;
    const bool done = writable || mprotect(page, 4096, PROT_READ | PROT_WRITE | PROT_EXEC) == 0;
    if (done) {
        __atomic_store_n(code, plain, __ATOMIC_RELAXED);
        __builtin___clear_cache(reinterpret_cast<char*>(code), reinterpret_cast<char*>(code + 1));
        if (!writable) mprotect(page, 4096, PROT_READ | PROT_EXEC);
        static std::atomic<unsigned> count;
        const unsigned n = count.fetch_add(1, std::memory_order_relaxed) + 1;
        if (n <= 20 || n % 100 == 0) {
            char text[96];
            const int length = std::snprintf(text, sizeof(text), "[unaligned] %u: %#llx is plain now\n", n,
                                             (unsigned long long)(pc - native_modules[0].code_begin));
            (void)!write(2, text, length);
        }
    }
    busy.clear(std::memory_order_release);
    return done;
}

// SHADPS4_HOT_SKIP=elf_addr,... or elf_from-elf_to,...: those functions keep their old copy.
static bool HotSkipped(uint64_t elf) {
    static const char* list = std::getenv("SHADPS4_HOT_SKIP");
    for (const char* p = list; p && *p;) {
        char* end = nullptr;
        const uint64_t from = std::strtoull(p, &end, 16);
        if (end == p) break;
        const uint64_t to = *end == '-' ? std::strtoull(end + 1, &end, 16) : from;
        if (elf >= from && elf <= to) return true;
        p = *end ? end + 1 : end;
    }
    return false;
}

// Libraries of the new translator read the scene size from variables instead of fixed constants.
static void SetSceneVariables(void* handle) {
    auto* set = reinterpret_cast<void (*)(uint32_t, uint32_t)>(dlsym(handle, "rx_hot_scene"));
    if (const auto [width, height] = WantedSceneSize(); set && height) set(width, height);
}

// librx_hot.so holds better compiled copies of the functions that cost the most time. It is looked for
// next to the translated module, or at SHADPS4_NATIVE_HOT (empty: not used).
static void LoadHotFunctions(const char* path, rx::GuestFunction (*lookup)(uint64_t), uintptr_t module_base) {
    const char* set = std::getenv("SHADPS4_NATIVE_HOT");
    std::string file = set ? set : path;
    if (!set) {
        const size_t slash = file.rfind('/');
        file = (slash == std::string::npos ? std::string() : file.substr(0, slash + 1)) + "librx_hot.so";
    }
    if (file.empty() || access(file.c_str(), R_OK)) return;
    void* handle = dlopen(file.c_str(), RTLD_NOW | RTLD_LOCAL);
    auto* init = handle ? reinterpret_cast<long (*)(uint64_t, rx::GuestFunction (*)(uint64_t), bool (*)(void*, void*), bool (*)(uint64_t))>(
                              dlsym(handle, "rx_hot_init"))
                        : nullptr;
    if (!init) {
        std::fprintf(stderr, "guest_cpu: cannot use %s: %s\n", file.c_str(), dlerror());
        return;
    }
    SetSceneVariables(handle);
    std::fprintf(stderr, "Guest CPU: %ld functions from %s\n", init(module_base, lookup, RedirectCode, HotSkipped), file.c_str());
}

// The functions that cost the most time lie next to each other at the start of the code of a library
// that was linked with their order (recompiler/hot_order.txt). Large pages for those few megabytes:
// the workers of the game otherwise wait for page tables all the time. Must run before the code does.
// SHADPS4_HOT_PAGES_CODE=0: as the file is mapped.
static void MoveHotCode(void* handle) {
    const char* env = std::getenv("SHADPS4_HOT_PAGES_CODE");
    auto* const range = static_cast<const uintptr_t*>(dlsym(handle, "rx_hot_code")); // first and last function
    if (!range || range[1] <= range[0] || (env && env[0] == '0')) return;
    constexpr uintptr_t Large = 2 << 20;
    struct Segment {
        uintptr_t at, begin, end;
    } code{range[0], 0, 0};
    dl_iterate_phdr([](dl_phdr_info* info, size_t, void* data) {
        auto& code = *static_cast<Segment*>(data);
        for (int i = 0; i < info->dlpi_phnum; ++i) {
            const auto& ph = info->dlpi_phdr[i];
            const uintptr_t begin = info->dlpi_addr + ph.p_vaddr;
            if (ph.p_type == PT_LOAD && (ph.p_flags & PF_X) && code.at >= begin && code.at < begin + ph.p_filesz) {
                code.begin = begin & ~uintptr_t(4095); // whole pages of the file are mapped
                code.end = begin + ph.p_filesz;
                return 1;
            }
        }
        return 0;
    }, &code);
    const uintptr_t from = std::max((code.at & ~(Large - 1)), (code.begin + Large - 1) & ~(Large - 1));
    const uintptr_t to = std::min((range[1] + Large - 1) & ~(Large - 1), code.end & ~(Large - 1));
    if (!code.begin || to <= from) return;
    const size_t bytes = to - from;
    auto* room = static_cast<char*>(mmap(nullptr, bytes + Large, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0));
    if (room == MAP_FAILED) return;
    auto* copy = reinterpret_cast<char*>((reinterpret_cast<uintptr_t>(room) + Large - 1) & ~(Large - 1));
    madvise(copy, bytes, MADV_HUGEPAGE);
    std::memcpy(copy, reinterpret_cast<const void*>(from), bytes);
    __builtin___clear_cache(copy, copy + bytes);
    // Writable as well: instructions are replaced now and then, which must not break up the pages.
    if (mprotect(copy, bytes, PROT_READ | PROT_WRITE | PROT_EXEC) ||
        mremap(copy, bytes, bytes, MREMAP_MAYMOVE | MREMAP_FIXED, reinterpret_cast<void*>(from)) == MAP_FAILED) {
        std::fprintf(stderr, "guest_cpu: the hot code stays where it is: %s\n", std::strerror(errno));
        munmap(room, bytes + Large);
        return;
    }
    __builtin___clear_cache(reinterpret_cast<char*>(from), reinterpret_cast<char*>(to));
    hot_code_begin = from;
    hot_code_end = to;
    std::fprintf(stderr, "Guest CPU: %zu MB of hot code in large pages at %#lx\n", bytes >> 20, (unsigned long)from);
}

long guest_cpu_load_native(const char* path, uintptr_t module_base) {
    void* handle = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!handle) {
        std::fprintf(stderr, "guest_cpu: cannot load %s: %s\n", path, dlerror());
        return -1;
    }
    MoveHotCode(handle);
    // The whole game from the new translator, or a module of the original RecompileX.
    using Lookup = rx::GuestFunction (*)(uint64_t);
    auto* start = reinterpret_cast<Lookup (*)(uint64_t)>(dlsym(handle, "rx_game_init"));
    auto* base = static_cast<uint64_t*>(dlsym(handle, "rx_module_base"));
    auto* lookup = start ? start(module_base) : reinterpret_cast<Lookup>(dlsym(handle, "rx_lookup"));
    if (!lookup || (!start && !base)) {
        std::fprintf(stderr, "guest_cpu: %s is not a translated module\n", path);
        return -1;
    }
    if (!start) *base = module_base;
    // SHADPS4_NATIVE_SKIP=elf_addr,...: send those translated functions back to the JIT (bisecting a
    // translation bug without rebuilding). Their entry becomes a jump to rx_skip_to_jit, which also
    // catches direct calls between translated functions.
    // (Of the game only, which is loaded first.)
    const bool library = native_module_count.load() != 0;
    if (const char* skip = std::getenv("SHADPS4_NATIVE_SKIP"); skip && skip[0] && !library) {
        for (const char* p = skip; *p;) {
            char* end = nullptr;
            const uint64_t elf = std::strtoull(p, &end, 16);
            if (end == p) break;
            p = *end ? end + 1 : end;
            auto* fn = reinterpret_cast<uint32_t*>(lookup(module_base + elf));
            if (!fn) {
                std::fprintf(stderr, "guest_cpu: no translated function at %#llx\n", (unsigned long long)elf);
                continue;
            }
            const uintptr_t page = reinterpret_cast<uintptr_t>(fn) & ~uintptr_t(4095);
            const size_t span = (reinterpret_cast<uintptr_t>(fn) + 24 > page + 4096) ? 8192 : 4096;
            if (mprotect(reinterpret_cast<void*>(page), span, PROT_READ | PROT_WRITE | PROT_EXEC)) {
                std::fprintf(stderr, "guest_cpu: cannot patch %#llx\n", (unsigned long long)elf);
                continue;
            }
            fn[0] = 0x58000070; // ldr x16, #12  (handler)
            fn[1] = 0x58000091; // ldr x17, #16  (guest address)
            fn[2] = 0xd61f0200; // br  x16
            const uint64_t handler = reinterpret_cast<uint64_t>(&rx_skip_to_jit);
            const uint64_t guest = module_base + elf;
            std::memcpy(fn + 3, &handler, 8);
            std::memcpy(fn + 5, &guest, 8);
            __builtin___clear_cache(reinterpret_cast<char*>(fn), reinterpret_cast<char*>(fn + 7));
            mprotect(reinterpret_cast<void*>(page), span, PROT_READ | PROT_EXEC);
            std::fprintf(stderr, "Guest CPU: %#llx runs on the JIT\n", (unsigned long long)elf);
        }
    }
    if (start) {
        AddNativeModule(lookup); // an original module registers itself
        SetSceneVariables(handle);
    } else {
        SetSceneHeight(lookup, module_base);
        LoadHotFunctions(path, lookup, module_base);
    }
    // Count the translated functions: the table is sorted and rx_lookup bisects it.
    std::fprintf(stderr, "Guest CPU: translated module %s at %#lx\n", path, (unsigned long)module_base);
    native_enabled.store(std::getenv("SHADPS4_NATIVE") == nullptr || std::getenv("SHADPS4_NATIVE")[0] != '0');
    return 1;
}

static void* NativeLookupFn(uintptr_t fn) {
    return reinterpret_cast<void*>(NativeLookup(fn));
}
static uint64_t CallNativeFn(void* f, unsigned count, const uint64_t* args, unsigned vec_count,
                             const __uint128_t* vecs, __uint128_t* vec_result) {
    return CallNative(reinterpret_cast<rx::GuestFunction>(f), count, args, vec_count, vecs, vec_result);
}
