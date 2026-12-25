// dark <film.rgb>: black single frames, and blocks (16x9 grid) that go dark/bright for 1-3 frames while the picture goes on; 160x90 RGB film
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define Z 43200
int main(int c,char**v){FILE*f=fopen(v[1],"rb");fseek(f,0,2);long n=ftell(f)/Z;rewind(f);float*g=malloc(n*144*4);unsigned char b[Z];
for(long i=0;i<n;i++){fread(b,1,Z,f);float*q=g+i*144;memset(q,0,576);for(int y=0;y<90;y++)for(int x=0;x<160;x++){int k=(y*160+x)*3;q[y/10*16+x/10]+=(b[k]+b[k+1]+b[k+2])/300.f;}}
long nb=0,nl=0;int*h=calloc(n,4);
for(long i=3;i<n-4;i++){float*q=g+i*144;float m=0,p=0;for(int k=0;k<144;k++){m+=q[k];p+=q[k-144];}
 if(m/144<.5&&p/144>3){nb++;h[i]=1000;continue;}
 int bad=0;for(int k=0;k<144;k++)for(int w=1;w<=3;w++){float a=g[(i-1)*144+k],a2=g[(i-2)*144+k],z=g[(i+w)*144+k],z2=g[(i+w+(i+w<n-1))*144+k],d=0;for(int j=0;j<w;j++)d+=q[j*144+k];d/=w;
  float s=(a+z)/2;if(fabsf(a-z)<.12f*s+1&&fabsf(a-a2)<.12f*s+1&&fabsf(z-z2)<.12f*s+1&&fabsf(d-s)>.25f*s+3){bad++;break;}}
 if(bad>=4){nl++;h[i]=bad;}}
printf("%ld frames, black after a picture: %ld, blocks of light that jump: %ld\n",n,nb,nl);
for(long s=0;s<n;s+=300){int x=0,y=0,mx=0;for(long i=s;i<s+300&&i<n;i++){if(h[i]==1000)x++;else if(h[i]){y++;if(h[i]>mx)mx=h[i];}}if(x||y)printf("%ld: black %d, jumps %d (max %d of 144 blocks)\n",s,x,y,mx);}
if(c>2)for(long i=0;i<n;i++)if(h[i])printf("%ld:%d ",i,h[i]);}
