#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <time.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include "drm.h"
#include "msm_drm.h"
#ifndef MSM_BO_CACHED_COHERENT
#define MSM_BO_CACHED_COHERENT 0x080000
#endif
#define SZ (4u<<20)
static double now(){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec/1e6;}
static int check(const char*what,volatile uint32_t*p,unsigned first,unsigned n){unsigned bad=0,ex=0;for(unsigned i=0;i<n;i++)if(p[i*1024]!=0xabc00000u+first+i){if(!bad)ex=p[i*1024];bad++;}
 printf("%-46s bad pages %u of %u (first %x)\n",what,bad,n,ex);return bad;}
int main(){int d=open("/dev/dri/renderD128",O_RDWR|O_CLOEXEC);if(d<0){perror("open");return 1;}
 struct drm_msm_gem_new r={.size=SZ,.flags=MSM_BO_CACHED_COHERENT};if(ioctl(d,DRM_IOCTL_MSM_GEM_NEW,&r)){perror("new");return 1;}
 struct drm_prime_handle p={.handle=r.handle,.flags=DRM_CLOEXEC|DRM_RDWR};if(ioctl(d,DRM_IOCTL_PRIME_HANDLE_TO_FD,&p)){perror("prime");return 1;}
 int fd=p.fd;
 uint32_t*a=mmap(0,SZ,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(a==MAP_FAILED){perror("mmap");return 1;}
 double t=now();for(unsigned i=0;i<1024;i++)a[i*1024]=0xabc00000u+i;printf("first touch of 1024 pages: %.3f ms\n",now()-t);
 // the bug: a mapping with an offset
 uint32_t*b=mmap(0,1<<20,PROT_READ|PROT_WRITE,MAP_SHARED,fd,1<<20);if(b!=MAP_FAILED){check("mmap with offset 1 MiB",b,256,256);}else perror("mmap offset");
 // workaround: map all, touch all, move the part
 double tt=0;int bad=0;uint32_t*win=mmap(0,64u<<20,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
 t=now();uint32_t*tmp=mmap(0,SZ,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);volatile uint32_t s=0;for(unsigned i=0;i<1024;i++)s+=tmp[i*1024];
 double t1=now();void*m=mremap((char*)tmp+(1<<20),1<<20,1<<20,MREMAP_MAYMOVE|MREMAP_FIXED,(char*)win+(8<<20));
 double t2=now();if(m==MAP_FAILED){perror("mremap");return 1;}printf("map+touch %.3f ms, move of 1 MiB %.3f ms\n",t1-t,t2-t1);
 uint32_t*v=m;bad+=check("moved piece",v,256,256);
 for(unsigned i=0;i<256;i+=3)if(mprotect(v+i*1024,4096,i%2?PROT_READ:PROT_NONE))perror("mprotect");
 for(unsigned i=0;i<256;i+=3)mprotect(v+i*1024,4096,PROT_READ|PROT_WRITE);
 bad+=check("moved piece after 86 protections",v,256,256);
 for(unsigned i=0;i<256;i++)v[i*1024+1]=0x55500000+i;for(unsigned i=0;i<256;i++)if(a[(256+i)*1024+1]!=0x55500000+i)bad++;
 printf("writes through the piece seen in the first view, errors so far %d\n",bad);
 // protections first, then the first write
 uint32_t*tmp2=mmap(0,SZ,PROT_READ,MAP_SHARED,fd,0);for(unsigned i=0;i<1024;i++)s+=tmp2[i*1024];
 for(unsigned i=512;i<1024;i+=5)mprotect(tmp2+i*1024,4096,PROT_READ|PROT_WRITE);
 for(unsigned i=512;i<1024;i+=5)tmp2[i*1024+2]=0x66600000+i;for(unsigned i=512;i<1024;i+=5)if(a[i*1024+2]!=0x66600000+i)bad++;
 bad+=check("read only view, some pages writable later",tmp2,0,1024);
 // moving once more a piece that was split
 void*m2=mremap(tmp2+512*1024,1<<20,1<<20,MREMAP_MAYMOVE|MREMAP_FIXED,(char*)win+(16<<20));printf("move of a split range: %s\n",m2==MAP_FAILED?strerror(errno):"ok");
 printf("errors %d\n",bad);return 0;}
