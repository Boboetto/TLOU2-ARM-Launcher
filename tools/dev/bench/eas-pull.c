// pull <pid> <period us> <seconds> <mode>: experiment. On each core sleeps a thread of the lowest class (SCHED_IDLE), which only gets to
// run when nobody else wants the core. When it does, it looks for a worker of the game that stands in line on another core and fetches it.
// mode bit 0: also to the small cores (0-2), but only from small ones; bit 1: small ones take from everywhere; bit 2: only count
#define _GNU_SOURCE
#include <dirent.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#define MAX 40
static struct { int tid, fd, movable; atomic_llong taken; cpu_set_t first; char name[17]; } t[MAX];
static int nt, period, mode, secs;
static atomic_long scans, pulls, seen;
static atomic_int stop;
static long long now(void){struct timespec s;clock_gettime(CLOCK_MONOTONIC,&s);return s.tv_sec*1000000000ll+s.tv_nsec;}
static void* on(void* a){
  int me=(int)(long)a; cpu_set_t c; CPU_ZERO(&c); CPU_SET(me,&c); sched_setaffinity(0,sizeof c,&c);
  struct sched_param p={0}; if(sched_setscheduler(0,SCHED_IDLE,&p))perror("idle");
  char b[512];
  while(!stop){
    struct timespec s={0,period*1000l}; clock_nanosleep(CLOCK_MONOTONIC,0,&s,0);
    int cpu[MAX],cnt[8]={0}; scans++;
    for(int i=0;i<nt;i++){
      cpu[i]=-1; int n=pread(t[i].fd,b,sizeof b-1,0); if(n<=0)continue; b[n]=0;
      char*q=strrchr(b,')'); if(!q||q[2]!='R')continue; q+=2;
      for(int k=3;k<39&&q;k++)q=strchr(q+1,' '); if(!q)continue;
      cpu[i]=atoi(q+1); if(cpu[i]>=0&&cpu[i]<8)cnt[cpu[i]]++;
    }
    if(cnt[me])continue; // somebody has come meanwhile
    for(int i=0;i<nt;i++){
      if(cpu[i]<0||!t[i].movable||cnt[cpu[i]]<2)continue;
      if(me<3&&!(mode&2)&&!((mode&1)&&cpu[i]<3))continue;
      long long last=t[i].taken,n=now(); if(n-last<200000||!atomic_compare_exchange_strong(&t[i].taken,&last,n))continue;
      seen++; if(mode&4)break;
      if(!sched_setaffinity(t[i].tid,sizeof c,&c))pulls++;
      sched_setaffinity(t[i].tid,sizeof c,&t[i].first); break;
    }
  }
  return 0;}
int main(int ac,char**av){
  int pid=atoi(av[1]); period=atoi(av[2]); secs=atoi(av[3]); mode=ac>4?atoi(av[4]):0;
  char f[128]; snprintf(f,128,"/proc/%d/task",pid); DIR*d=opendir(f); struct dirent*e; if(!d)return 1;
  const char*busy[]={"NdJobWorker","shadPS4:Rendere","shadPS4:GpuComm","shadPS4:VkRecor","shadPS4:CpuShad","shadPS4:Tables","shadPS4:AjmWork","shadPS4:GpuSche"};
  while((e=readdir(d))&&nt<MAX){int tid=atoi(e->d_name); if(!tid)continue; char n[32]={0}; snprintf(f,128,"/proc/%d/task/%d/comm",pid,tid); int h=open(f,O_RDONLY); if(h<0)continue; if(read(h,n,31)<0){} close(h);
    for(int k=0;k<8;k++)if(!strncmp(n,busy[k],strlen(busy[k]))){t[nt].tid=tid; t[nt].movable=k==0; snprintf(f,128,"/proc/%d/task/%d/stat",pid,tid); t[nt].fd=open(f,O_RDONLY); sched_getaffinity(tid,sizeof(cpu_set_t),&t[nt].first); memcpy(t[nt].name,n,16); nt++; break;}}
  pthread_t h[8]; for(long i=0;i<8;i++)pthread_create(&h[i],0,on,(void*)i);
  sleep(secs); stop=1; for(int i=0;i<8;i++)pthread_join(h[i],0);
  for(int i=0;i<nt;i++)if(t[i].movable)sched_setaffinity(t[i].tid,sizeof(cpu_set_t),&t[i].first);
  printf("%d threads watched, %.0f looks/s, %.0f in line/s, %.0f fetched/s\n",nt,(double)scans/secs,(double)seen/secs,(double)pulls/secs); return 0;}
