// ord <cpu>: what ordered loads (ldapr) and stores (stlr) cost against plain ones on this core
#define _GNU_SOURCE
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e9+t.tv_nsec;}
typedef struct { uint64_t a,b,c,d,e,f,g,h; } Obj;
static Obj* o; static uint32_t* idx;
#define LDR(d,p) asm volatile("ldr %0,[%1]":"=r"(d):"r"(p):)
#define LDA(d,p) asm volatile(".arch_extension rcpc\nldapr %0,[%1]":"=r"(d):"r"(p):)
// the work of a game's loop over objects that lie apart: some fields of each, a little arithmetic, a result stored
#define LOOP(NAME,LD,ST) __attribute__((noinline)) static uint64_t NAME(uint32_t n,uint64_t* out){ uint64_t s=0; \
 for(uint32_t i=0;i<n;++i){ Obj* p=&o[idx[i]]; uint64_t a,b,c,d,e; LD(a,&p->a); LD(b,&p->b); LD(c,&p->c); LD(d,&p->d); LD(e,&p->e); \
  s+=(a^b)+(c&d)+e; if(s&1) s+=3; ST(s,&out[i&1023]); ST(a,&out[(i+7)&1023]); } return s; }
#define STR(v,p) asm volatile("str %0,[%1]"::"r"(v),"r"(p):"memory")
#define STL(v,p) asm volatile("stlr %0,[%1]"::"r"(v),"r"(p):"memory")
LOOP(plain,LDR,STR) LOOP(loads,LDA,STR) LOOP(stores,LDR,STL) LOOP(both,LDA,STL)
int main(int c,char**v){ cpu_set_t s; CPU_ZERO(&s); CPU_SET(atoi(v[1]),&s); sched_setaffinity(0,sizeof s,&s);
 static uint64_t out[1024]; size_t max=(64u<<20)/sizeof(Obj); o=aligned_alloc(4096,max*sizeof(Obj)); for(size_t i=0;i<max;++i) o[i]=(Obj){i,i*3,i*5,i*7,i*11,i,i,i};
 uint32_t N=1<<17; idx=malloc(4*N);
 size_t set[]={16<<10,256<<10,2<<20,64<<20};
 for(int k=0;k<4;++k){ size_t m=set[k]/sizeof(Obj); uint32_t r=1; for(uint32_t i=0;i<N;++i){ r=r*1664525u+1013904223u; idx[i]=(r>>8)%m; }
  uint64_t (*f[])(uint32_t,uint64_t*)={plain,loads,stores,both}; double best[4]; volatile uint64_t x;
  for(int j=0;j<4;++j){ best[j]=1e18; for(int t=0;t<6;++t){ double b=now(); x=f[j](N,out); b=now()-b; if(b<best[j]) best[j]=b; } }
  printf("cpu%s data %5zu KB: plain %.2f ns, ordered loads %.2f, ordered stores %.2f, both %.2f  (x%.2f)\n",v[1],set[k]>>10,best[0]/N,best[1]/N,best[2]/N,best[3]/N,best[3]/best[0]); }
 (void)c; }
