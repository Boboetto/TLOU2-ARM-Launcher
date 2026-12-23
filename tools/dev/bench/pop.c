// pop <film.rgb> [from] [limit]: pixels that change for 1 to 6 frames and return, while what is around the
// change stays. Film: 160x90 RGB per frame. Prints the frames with the most of them, writes a map (pop.pgm).
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#define N 14400
int main(int c,char**v){int h=open(v[1],O_RDONLY);struct stat s;fstat(h,&s);long n=s.st_size/43200,from=c>2?atol(v[2]):1;int T=c>3?atoi(v[3]):10;
 const unsigned char*f=mmap(0,s.st_size,PROT_READ,MAP_SHARED,h,0);unsigned char*l=malloc(n*N);long*cnt=calloc(n*7,8),*dark=calloc(n,8);unsigned*map=calloc(N,4);
 for(long i=0;i<n*N;i++)l[i]=(f[i*3]*2+f[i*3+1]*5+f[i*3+2])/8;
 for(long i=from;i<n-8;i++){const unsigned char*a=l+(i-1)*N;int still=0;for(int p=0;p<N;p++)still+=abs(l[i*N+p]-a[p])<4;if(still<N/2)continue; // a cut or fast camera
  for(int p=0;p<N;p++){int d=l[i*N+p]-a[p];if(abs(d)<T)continue;int k;for(k=1;k<=6;k++){int e=l[(i+k)*N+p]-a[p];if(abs(e)<=abs(d)/4)break;if(e*d<0||abs(e)<abs(d)/2){k=9;break;}}
   if(k<=6){cnt[i*7+k]++;cnt[i*7]++;dark[i]+=d<0;map[p]++;}}}
 long tot=0,fr=0;for(long i=0;i<n;i++){tot+=cnt[i*7];fr+=cnt[i*7]>60;}
 printf("%ld frames, %ld popping pixels per frame, %ld frames with more than 60\n",n,tot/(n-from),fr);
 for(int t=0;t<16;t++){long b=0;for(long i=1;i<n;i++)if(cnt[i*7]>cnt[b*7])b=i;if(!cnt[b*7])break;printf("  frame %ld: %ld pixels, %ld darker; back after 1:%ld 2:%ld 3:%ld 4:%ld 5:%ld 6:%ld\n",b,cnt[b*7],dark[b],cnt[b*7+1],cnt[b*7+2],cnt[b*7+3],cnt[b*7+4],cnt[b*7+5],cnt[b*7+6]);cnt[b*7]=0;}
 unsigned m=1;for(int p=0;p<N;p++)if(map[p]>m)m=map[p];FILE*o=fopen("/tmp/pop.pgm","wb");fprintf(o,"P5 160 90 255\n");for(int p=0;p<N;p++)fputc(map[p]*255/m,o);printf("most at one pixel: %u\n",m);}
