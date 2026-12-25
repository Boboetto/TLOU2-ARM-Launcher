// match <ref.rgb> <film.rgb> [least 0.9] [step 5]: for each picture of the reference (160x90 RGB, 10 s apart) the most similar one of the film: "corr ref film". Brightness and contrast do not count.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define Z 43200
#define W 32
#define H 18
#define K (W*H)
static long load(const char*p,int step,float**o){FILE*f=fopen(p,"rb");fseek(f,0,2);long n=ftell(f)/Z/step;float*g=calloc(n*K,4);unsigned char b[Z];
 for(long i=0;i<n;i++){fseek(f,i*step*(long)Z,0);if(fread(b,1,Z,f)!=Z)break;float*q=g+i*K,m=0,s=0;
  for(int y=0;y<90;y++)for(int x=0;x<160;x++){int k=(y*160+x)*3;q[y/5*W+x/5]+=(b[k]+2*b[k+1]+b[k+2])/100.f;}
  for(int k=0;k<K;k++){q[k]=sqrtf(q[k]);m+=q[k];}m/=K;for(int k=0;k<K;k++){q[k]-=m;s+=q[k]*q[k];}
  float r=s/K>.02f?1/sqrtf(s):0;for(int k=0;k<K;k++)q[k]*=r;}fclose(f);*o=g;return n;}
int main(int c,char**v){float least=c>3?atof(v[3]):.9f;int step=c>4?atoi(v[4]):5;float*r,*g;long nr=load(v[1],1,&r),n=load(v[2],step,&g);
 for(long i=0;i<nr;i++){float best=-1;long at=0;for(long j=0;j<n;j++){float s=0,*a=r+i*K,*b=g+j*K;for(int k=0;k<K;k++)s+=a[k]*b[k];if(s>best){best=s;at=j;}}if(best>=least)printf("%.3f %ld %ld\n",best,i,at*step);}}
