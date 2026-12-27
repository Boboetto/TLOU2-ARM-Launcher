// nap <cpu> <seconds>: a thread of the lowest class (SCHED_IDLE) that rests in WFE on one small core. For the
// scheduler that core is full, so it stops packing threads together to save energy and looks for free cores
// instead (rd->overutilized). Everything else pushes this thread aside at once. Ends by itself.
#define _GNU_SOURCE
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
int main(int n, char** v) {
    cpu_set_t c; CPU_ZERO(&c); CPU_SET(atoi(v[1]), &c);
    struct sched_param p = {0};
    if (sched_setaffinity(0, sizeof c, &c) || sched_setscheduler(0, SCHED_IDLE, &p)) { perror("nap"); return 1; }
    struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a);
    double s = atof(v[2]);
    for (;;) {
        for (int i = 0; i < 1000; ++i) asm volatile("wfe");
        clock_gettime(CLOCK_MONOTONIC, &b);
        if (b.tv_sec - a.tv_sec + (b.tv_nsec - a.tv_nsec) * 1e-9 >= s) return 0;
    }
}
