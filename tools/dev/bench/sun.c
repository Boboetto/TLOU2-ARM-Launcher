// sun <film.rgb> [percent of blocks]: places that lose light for a few frames and get it back.
// Film: 160x90 RGB per frame. Prints first frame, length, blocks lost of 144, mean before / during.
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <math.h>
#define B 144
int main(int c,char**v){int h=open(v[1],O_RDONLY);struct stat s;fstat(h,&s);long n=s.st_size/43200;double p=c>2?atof(v[2]):3;
 const unsigned char*f=mmap(0,s.st_size,PROT_READ,MAP_SHARED,h,0);float(*b)[B]=calloc(n,sizeof*b);float*m=calloc(n,4);
 for(long i=0;i<n;i++){for(int y=0;y<90;y++)for(int x=0;x<160;x++){const unsigned char*q=f+i*43200+(y*160+x)*3;b[i][y/10*16+x/10]+=(q[0]+q[1]+q[2])/300.f;}
  for(int k=0;k<B;k++)m[i]+=b[i][k]/B;}
 int dips=0,bad=0;for(long i=1;i<n-9;i++){if(m[i-1]<5)continue;int lost=0;char l[B];
  for(int k=0;k<B;k++){float d=b[i-1][k]-b[i][k];l[k]=d>fmaxf(6,b[i-1][k]*.25f);lost+=l[k];}
  if(lost*100./B<p)continue;
  for(int w=1;w<=8;w++){int back=0;for(int k=0;k<B;k++)back+=l[k]&&fabsf(b[i+w][k]-b[i-1][k])<fmaxf(4,b[i-1][k]*.15f);
   if(back>lost*.7){printf("  frame %ld for %d: %d blocks, mean %.1f > %.1f\n",i,w,lost,m[i-1],m[i]);dips++;bad+=w;i+=w;break;}}}
 printf("%ld frames, %d dips, %d bad frames\n",n,dips,bad);}
