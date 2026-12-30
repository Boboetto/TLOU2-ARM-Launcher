// LD_PRELOAD=maplog.so MAPLOG=<file>: every mapping of graphics memory into the GPU's address space, with its time and the
// name of the buffer, for maplog.py, which tells what lay at an address where the GPU found nothing.
// Records of 40 bytes: time (ns, wall clock), operation (0 unmap, 1 map, 2 map nothing, 9 name), handle, address, length, flags; a name's text stands in address and length.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
#include "drm-uapi/msm_drm.h"
struct note { uint64_t t; uint32_t op, handle; uint64_t iova, range; uint32_t flags, tid; };
static struct note buf[4096]; static int n, file = -1;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int (*next)(int, unsigned long, ...);
static uint64_t now(void) { struct timespec t; clock_gettime(CLOCK_REALTIME, &t); return t.tv_sec * 1000000000ull + t.tv_nsec; }
static void flush(void) { if (n) { ssize_t r = write(file, buf, n * sizeof(buf[0])); (void)r; n = 0; } }
static void put(struct note x) { x.tid = gettid(); pthread_mutex_lock(&lock); buf[n++] = x; if (n == 4096) flush(); pthread_mutex_unlock(&lock); }
static void *often(void *a) { for (;;) { sleep(1); pthread_mutex_lock(&lock); flush(); pthread_mutex_unlock(&lock); } return a; }
static void init(void) {
    next = dlsym(RTLD_NEXT, "ioctl");
    char path[512]; ssize_t k = readlink("/proc/self/exe", path, 511); path[k > 0 ? k : 0] = 0;
    if (!strstr(path, "/shadps4") || !getenv("MAPLOG")) return;
    file = open(getenv("MAPLOG"), O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    pthread_t t; pthread_create(&t, 0, often, 0); pthread_detach(t);
}
static pthread_once_t once = PTHREAD_ONCE_INIT;
int ioctl(int fd, unsigned long request, ...) {
    va_list ap; va_start(ap, request); void *arg = va_arg(ap, void *); va_end(ap);
    pthread_once(&once, init);
    if (file < 0) return next(fd, request, arg);
    uint32_t q = (uint32_t)request; uint64_t t = now();
    int r = next(fd, request, arg);
    if (r == 0 && q == (uint32_t)DRM_IOCTL_MSM_VM_BIND) {
        struct drm_msm_vm_bind *b = arg;
        const char *p = b->nr_ops == 1 ? (const char *)&b->op : (const char *)(uintptr_t)b->ops;
        for (uint32_t i = 0; i < b->nr_ops; i++) {
            const struct drm_msm_vm_bind_op *o = (const void *)(p + (uint64_t)i * (b->nr_ops == 1 ? 0 : b->op_stride));
            put((struct note){t, o->op == MSM_VM_BIND_OP_MAP ? 1 : o->op == MSM_VM_BIND_OP_UNMAP ? 0 : 2, o->handle, o->iova, o->range, b->queue_id, 0});
        }
    } else if (r == 0 && q == (uint32_t)DRM_IOCTL_MSM_GEM_INFO) {
        struct drm_msm_gem_info *g = arg;
        if (g->info == MSM_INFO_SET_NAME) {
            struct note x = {t, 9, g->handle, 0, 0, 0, 0}; char name[16] = {0};
            uint32_t len = g->len < 16 ? g->len : 16; memcpy(name, (const void *)(uintptr_t)g->value, len);
            memcpy(&x.iova, name, 8); memcpy(&x.range, name + 8, 8); put(x);
        }
    }
    return r;
}
