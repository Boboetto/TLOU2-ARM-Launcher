// gcnscan3 <out.bin> <file>...: finds the GPU programs of the console in your own game files and counts their operations. Each record of out.bin: u64 hash, u32 words, the words, 28 bytes of header. Output lines: <category> <op> <times> <programs> <first program's hash>
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
typedef uint32_t u32;typedef uint64_t u64;
enum{SOP1,SOPC,SOPP,SOPK,SOP2,SMRD,VOP1,VOPC,VOP2,VOP3,VINTRP,DS,FLAT,MUBUF,MTBUF,MIMG,EXP,BAD,NC};
const char*N[]={"SOP1","SOPC","SOPP","SOPK","SOP2","SMRD","VOP1","VOPC","VOP2","VOP3","VINTRP","DS","FLAT","MUBUF","MTBUF","MIMG","EXP","BAD"};
static u64 cnt[NC][512],pr[NC][512],first[NC][512],stamp[NC][512];
static u64*seen;static u64 cap=1<<20,np;
static int add(u64 h){for(u64 i=h&(cap-1);;i=(i+1)&(cap-1)){if(!seen[i]){seen[i]=h;np++;return 1;}if(seen[i]==h)return 0;}}
static void use(int c,u32 op,u64 h){op&=511;cnt[c][op]++;if(stamp[c][op]!=np){stamp[c][op]=np;pr[c][op]++;}if(!first[c][op])first[c][op]=h;}
static void walk(const u32*w,u32 n,u64 h){u32 far=0;for(u32 i=0;i<n;){u32 x=w[i];int c;u32 op,len=1,s0=x&255,s1=x>>8&255;
 if(x>>23==0x17d){c=SOP1;op=x>>8&255;len+=s0==255;}
 else if(x>>23==0x17e){c=SOPC;op=x>>16&127;len+=s0==255||s1==255;}
 else if(x>>23==0x17f){c=SOPP;op=x>>16&127;}
 else if(x>>28==0xb){c=SOPK;op=x>>23&31;len+=op==21;}
 else if(x>>30==2){c=SOP2;op=x>>23&127;len+=s0==255||s1==255;}
 else if(x>>27==0x18){c=SMRD;op=x>>22&31;len+=!(x>>8&1)&&s0==255;}
 else if(x>>25==0x3f){c=VOP1;op=x>>9&255;len+=(x&511)==255;}
 else if(x>>25==0x3e){c=VOPC;op=x>>17&255;len+=(x&511)==255;}
 else if(x>>31==0){c=VOP2;op=x>>25&63;len+=(x&511)==255||op==32||op==33;}
 else if(x>>26==0x34){c=VOP3;op=x>>17&511;len=2;if(op<256)c=VOPC;else if(op<320){c=VOP2;op-=256;}else if(op>=384){c=VOP1;op-=384;}}
 else if(x>>26==0x32){c=VINTRP;op=x>>16&3;}
 else if(x>>26==0x36){c=DS;op=x>>18&255;len=2;}
 else if(x>>26==0x37){c=FLAT;op=x>>18&127;len=2;}
 else if(x>>26==0x38){c=MUBUF;op=x>>18&127;len=2;}
 else if(x>>26==0x3a){c=MTBUF;op=x>>16&7;len=2;}
 else if(x>>26==0x3c){c=MIMG;op=x>>18&127;len=2;}
 else if(x>>26==0x3e){c=EXP;op=0;len=2;}
 else{c=BAD;op=x>>26;}
 use(c,op,h);if(c==SOPP&&(op==2||(op>=4&&op<=9))){int64_t t=(int64_t)i+1+(int16_t)(x&0xffff);if(t>far&&t<n)far=t;}if(c==SOPP&&op==1&&i>=far)return;i+=len;}}
int main(int a,char**v){seen=calloc(cap,8);FILE*o=v[1][0]=='-'?0:fopen(v[1],"ab");size_t B=8<<20,T=1<<20;unsigned char*b=aligned_alloc(4096,B+T+4096);u64 hits=0;
 for(int k=2;k<a;k++){int f=open(v[k],O_RDONLY);if(f<0)continue;struct stat s;fstat(f,&s);size_t have=0;u64 rd=0;
  for(;;){size_t g=0;while(g<B){ssize_t r=read(f,b+have+g,B-g);if(r<=0)break;g+=r;}posix_fadvise(f,0,rd,POSIX_FADV_DONTNEED);rd+=g;size_t e=have+g,lim=g<B?e:(e>T?e-T:0);u32 sig=0xbeeb03ff;unsigned char*p=b,*z=b+lim;
   while(p<z&&(p=memmem(p,z-p,&sig,4))){u32 imm;if(p+8>b+e)break;memcpy(&imm,p+4,4);u64 off=((u64)imm+1)*8;if(off<T-32&&p+off+28<=b+e&&!memcmp(p+off,"OrbShdr",7)){hits++;u32 n=off/4;u64 h=0xcbf29ce484222325;u32*w=malloc(off);memcpy(w,p,off);for(u32 i=0;i<n;i++)h=(h^w[i])*0x100000001b3;if(!h)h=1;
      if(np<cap/2&&add(h)){if(o){fwrite(&h,8,1,o);fwrite(&n,4,1,o);fwrite(w,4,n,o);fwrite(p+off,1,28,o);}walk(w,n,h);}free(w);p+=8;}else p+=4;}
   if(g<B)break;memmove(b,b+lim,e-lim);have=e-lim;}
  close(f);fprintf(stderr,"%s: %llu found, %llu different\n",(strrchr(v[k],'/')?strrchr(v[k],'/')+1:v[k]),(unsigned long long)hits,(unsigned long long)np);}
 if(o)fclose(o);for(int c=0;c<NC;c++)for(int i=0;i<512;i++)if(cnt[c][i])printf("%s %d %llu %llu %016llx\n",N[c],i,(unsigned long long)cnt[c][i],(unsigned long long)pr[c][i],(unsigned long long)first[c][i]);}
