// Measuring build of the game: writes the profile every 15 s (the game is ended from outside).
#include <cstdio>
#include <cstdlib>
#include <pthread.h>
#include <sched.h>
#include <unistd.h>
extern "C" int __llvm_profile_write_file(void);
extern "C" void __llvm_profile_set_filename(const char*);
extern "C" void __llvm_profile_reset_counters(void);
static void* Write(void*) {
    static char name[600];
    const char* folder = std::getenv("SHADPS4_GAME_PROFILE");
    std::snprintf(name, sizeof(name), "%s/game-%d.profraw", folder ? folder : "/var/tmp", (int)getpid());
    __llvm_profile_set_filename(name);
    // The start and the loading are not what counts: a file that appears starts the count anew.
    char go[620]; std::snprintf(go, sizeof(go), "%s/again", folder ? folder : "/var/tmp");
    for (unsigned i = 1;; ++i) {
        sleep(1);
        if (access(go, F_OK) == 0) { unlink(go); __llvm_profile_reset_counters(); std::fprintf(stderr, "[profile] counts from here\n"); i = 0; }
        else if (i % 15 == 0) { const int bad = __llvm_profile_write_file(); std::fprintf(stderr, "[profile] written %d\n", bad); }
    }
    return nullptr;
}
__attribute__((constructor)) static void Start() { pthread_t t; pthread_create(&t, nullptr, Write, nullptr); pthread_detach(t); }
