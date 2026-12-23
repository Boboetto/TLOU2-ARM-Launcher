// step <film.rgb> <first> <last> [percent]: frames in which several 8x9 blocks get darker or lighter at once (not a cut)
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <math.h>
int main(int c,char**v){int h=open(v[1],O_RDONLY);struct stat s;fstat(h,&s);long n=s.st_size/43200,a=atol(v[2]),b=atol(v[3]);if(b>n)b=n;float P=c>4?atof(v[4])/100:.05f;
 const unsigned char*f=mmap(0,s.st_size,PROT_READ,MAP_SHARED,h,0);static float m[2][200];int big=0;
 for(long i=a;i<b;i++){float*q=m[i&1],*o=m[~i&1];for(int k=0;k<200;k++)q[k]=0;for(int y=0;y<90;y++)for(int x=0;x<160;x++){const unsigned char*p=f+i*43200+(y*160+x)*3;q[y/9*20+x/8]+=(p[0]*2+p[1]*5+p[2])/8.f/72;}
  if(i==a)continue;int up=0,dn=0;for(int k=0;k<200;k++){float d=q[k]-o[k];if(fabsf(d)>.6f&&fabsf(d)>o[k]*P){if(d>0)up++;else dn++;}}
  if(up+dn>=4){printf("%ld:+%d-%d%s ",i,up,dn,up+dn>150?"(cut)":"");if(++big>200)break;}}
 puts("");}
