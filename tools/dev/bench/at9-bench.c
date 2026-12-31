// bench.c: decodes captured sound (SHADPS4_SOUND_DUMP: per superframe: 4 bytes configuration, u32 size, data) and writes the samples; time in ms on stderr
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "libatrac9.h"
#include "structures.h"
typedef struct { unsigned char config[4]; unsigned id, size; } Head;
int main(int n, char** a) {
	FILE* f = fopen(a[1], "rb"); fseek(f, 0, SEEK_END); long size = ftell(f); rewind(f); unsigned char* d = malloc(size + 64); if (fread(d, 1, size, f) != (size_t)size) return 1;
	FILE* o = n > 2 ? fopen(a[2], "wb") : 0; int rounds = n > 3 ? atoi(a[3]) : 1, bad = 0, frames = 0; struct timespec s, e;
	enum { M = 1 << 16 }; void** h = calloc(M, sizeof(void*)); double ms = 0;
	for (int r = 0; r < rounds; r++) {
		for (int i = 0; i < M; i++) if (h[i]) { free(h[i]); h[i] = 0; }
		for (long p = 0; p + (long)sizeof(Head) <= size;) {
			Head k; memcpy(&k, d + p, sizeof k); p += sizeof k; if (p + k.size > size) break;
			void** g = &h[k.id % M]; if (!*g) { *g = Atrac9GetHandle(); Atrac9InitDecoder(*g, k.config); }
			Atrac9CodecInfo c; Atrac9GetCodecInfo(*g, &c); static float pcm[256 * 8]; int used = 0;
			clock_gettime(CLOCK_MONOTONIC, &s);
			int rc = (k.config[0] == 0xFE) ? Atrac9Decode(*g, d + p, k.size, (short*)pcm, &used, 0) : -1;
			clock_gettime(CLOCK_MONOTONIC, &e); ms += (e.tv_sec - s.tv_sec) * 1e3 + (e.tv_nsec - s.tv_nsec) / 1e6; frames++;
			if (rc) bad++; else if (o && r == 0) fwrite(pcm, 2, c.frameSamples * c.channels, o);
			p += k.size;
		}
	}
	fprintf(stderr, "%d frames, %d bad, %.2f ms, %.2f us per frame\n", frames, bad, ms, ms * 1e3 / frames); return 0; }
