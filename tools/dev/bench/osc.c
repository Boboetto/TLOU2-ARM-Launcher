// osc <film.rgb> <first> <last>: blocks of 8x9 pixels whose light swings to and fro from frame to frame
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <math.h>
#define W 20
#define H 10
int main(int c,char**v){int h=open(v[1],O_RDONLY);struct stat s;fstat(h,&s);long n=s.st_size/43200,a=atol(v[2]),b=atol(v[3]);if(b>n-3)b=n-3;
 const unsigned char*f=mmap(0,s.st_size,PROT_READ,MAP_SHARED,h,0);static float m[20000][W*H];
 for(long i=a;i<b;i++)for(int y=0;y<90;y++)for(int x=0;x<160;x++){const unsigned char*q=f+i*43200+(y*160+x)*3;m[i-a][y/9*W+x/8]+=(q[0]*2+q[1]*5+q[2])/8.f/72;}
 long N=b-a;double glob=0;printf("swing between neighbouring frames in %% of the block's light (x1 frame), and jumps (>8%% within 1 frame that turn back within 3)\n");
 int J=0;static int jf[20000];for(int y=0;y<H;y++){for(int x=0;x<W;x++){int k=y*W+x;double e=0,mm=0;int j=0;for(long i=1;i<N-4;i++){float d=m[i][k]-(m[i-1][k]+m[i+1][k])/2;e+=d*d;mm+=m[i][k];
    float u=m[i][k]-m[i-1][k];if(fabsf(u)>fmaxf(1.2f,m[i-1][k]*.08f))for(int t=1;t<=3;t++)if(fabsf(m[i+t][k]-m[i-1][k])<fabsf(u)*.35f){j++;jf[i]++;break;}}
   mm/=N;printf("%4.1f/%-3d",100*sqrt(e/N)/(mm+1),j);J+=j;}puts("");}
 printf("jumps %d; frames with most:",J);for(int t=0;t<12;t++){long q=0;for(long i=1;i<N;i++)if(jf[i]>jf[q])q=i;if(!jf[q])break;printf(" %ld:%d",q+a,jf[q]);jf[q]=0;}puts("");}
