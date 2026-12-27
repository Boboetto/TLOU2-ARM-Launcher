// Only reads /proc and memory; the game is never stopped. Per thread: name, state, core, kernel function, system call, code addresses on the stack (module+offset)
#define _GNU_SOURCE
#include <dirent.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/uio.h>
#include <time.h>
#include <unistd.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec*1e-6;}
static struct {unsigned long a,b,off;char name[40];} maps[4096];static int nmaps;static int pid;
static void readmaps(void){char p[64],l[600];snprintf(p,64,"/proc/%d/maps",pid);FILE*f=fopen(p,"r");nmaps=0;while(f&&fgets(l,600,f)&&nmaps<4096){unsigned long a,b,o;char x[8],n[400]="";if(sscanf(l,"%lx-%lx %7s %lx %*s %*s %399[^\n]",&a,&b,x,&o,n)<4||x[2]!='x'||!n[0])continue;char*s=strrchr(n,'/');maps[nmaps].a=a;maps[nmaps].b=b;maps[nmaps].off=o;snprintf(maps[nmaps++].name,40,"%s",s?s+1:n);}if(f)fclose(f);}
static const char*where(unsigned long v,char*o){for(int i=0;i<nmaps;i++)if(v>=maps[i].a&&v<maps[i].b){sprintf(o,"%s+%lx",maps[i].name,v-maps[i].a+maps[i].off);return o;}return 0;}
static int rd(int tid,const char*w,char*b,int n){char p[96];snprintf(p,96,"/proc/%d/task/%d/%s",pid,tid,w);int f=open(p,O_RDONLY);if(f<0){b[0]=0;return 0;}int k=read(f,b,n-1);close(f);if(k<0)k=0;b[k]=0;return k;}
static FILE*out;static void sample(double since){char p[64];snprintf(p,64,"/proc/%d/task",pid);DIR*d=opendir(p);struct dirent*e;if(!d)return;(void)since;
 while((e=readdir(d))){int t=atoi(e->d_name);if(!t)continue;char st[600],w[80],sy[300];rd(t,"stat",st,600);char*q=strrchr(st,')');if(!q)continue;*q=0;char*nm=strchr(st,'(')+1;char s=q[2];long f[45]={0};int k=3;for(char*z=strtok(q+4," ");z&&k<44;z=strtok(0," "))f[++k]=atol(z);
  rd(t,"wchan",w,80);rd(t,"syscall",sy,300);unsigned long v[9]={0};int nr=-1;char*z=strtok(sy," \n");if(z)nr=atoi(z);int i=0;while((z=strtok(0," \n"))&&i<9)v[i++]=strtoul(z,0,0);unsigned long sp=0,pc=0;if(i>=2){pc=v[i-1];sp=v[i-2];}
  fprintf(out,"%-16s %c cpu%ld u%ld s%ld %s nr%d %lx %lx |",nm,s,f[39],f[14],f[15],w,nr,v[0],v[2]);
  if(sp&&s!='R'&&strncmp(w,"0",2)){static unsigned long m[1536];struct iovec l={m,sizeof m},r={(void*)sp,sizeof m};long n=process_vm_readv(pid,&l,1,&r,1,0);if(n<0){r.iov_len=l.iov_len=4096-(sp&4095);n=process_vm_readv(pid,&l,1,&r,1,0);}char o[80];int c=0;if(where(pc,o))fprintf(out," [%s]",o);for(long j=0;j<n/8&&c<16;j++)if(where(m[j],o)&&strncmp(o,"libc.",5)){fprintf(out," %s",o);c++;}}
  fprintf(out,"\n");}
 closedir(d);}
// stall.c <pid> <stop file> <seconds> [ms between looks, 40]: looks at all threads all the time and keeps the last 3 seconds; when the emulator (SHADPS4_STOP_FILE)
// writes how long the picture has just stood still, prints what was seen in that time
int main(int ac,char**av){pid=atoi(av[1]);int ms=ac>4?atoi(av[4]):40;double end=now()+atof(av[3])*1e3,mapped=0;long size=0;struct stat s;if(!stat(av[2],&s))size=s.st_size;
 enum{N=80};static char*buf[N];static size_t len[N];static double at[N];int k=0;
 while(now()<end){double t=now();if(t-mapped>20000){readmaps();mapped=t;}
  free(buf[k]);buf[k]=0;out=open_memstream(&buf[k],&len[k]);sample(0);fclose(out);at[k]=t;k=(k+1)%N;
  if(!stat(av[2],&s)&&s.st_size>size){FILE*f=fopen(av[2],"r");fseek(f,size,0);double ms=0;char l[40];while(fgets(l,40,f))ms=atof(l)>ms?atof(l):ms;fclose(f);size=s.st_size;double e=now();time_t c=time(0);struct tm*m=localtime(&c);printf("== stop of %.0f ms, %02d:%02d:%02d\n",ms,m->tm_hour,m->tm_min,m->tm_sec);
   for(int i=0;i<N;i++){int j=(k+i)%N;if(buf[j]&&at[j]>e-ms-120)printf("-- %.0f ms before the end\n%s",e-at[j],buf[j]);}fflush(stdout);}
  if(kill(pid,0))return 0;double r=ms-(now()-t);usleep(r>5?r*1000:5000);}
 return 0;}
