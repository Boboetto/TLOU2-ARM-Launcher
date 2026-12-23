// acmr.c <folder of SHADPS4_INDEX_DUMP> [frame]: vertices per triangle of the draws of a frame, as the game's index order gives them with caches of several sizes, and after Tipsify-like/Forsyth reordering
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
typedef uint32_t u32; typedef struct {char name[200]; u32 n,tris,uniq; u32 fifo[5],lru[5],batch[4]; u32 opt[3];} Ent;
static const int SZ[5]={8,16,24,32,64};
static u32 fifo(const u32*ix,u32 n,u32 nv,int s){u32*t=calloc(nv,4),c=s+1,m=0;for(u32 i=0;i<n;i++)if(c-t[ix[i]]>(u32)s){t[ix[i]]=c++;m++;}free(t);return m;}
static u32 lru(const u32*ix,u32 n,int s){u32 q[128];int k=0;u32 m=0;for(u32 i=0;i<n;i++){int j=0;for(;j<k&&q[j]!=ix[i];j++);if(j==k){m++;if(k<s)k++;j=k-1;}memmove(q+1,q,j*4);q[0]=ix[i];}return m;}
// groups that start anew after 's' distinct vertices: like hardware that fills waves
static u32 batch(const u32*ix,u32 n,u32 nv,u32 s){u32*t=calloc(nv,4),g=1,c=0,m=0;for(u32 i=0;i+2<n;i+=3){u32 add=0;for(int k=0;k<3;k++)add+=t[ix[i+k]]!=g;if(c+add>s){g++;c=0;}for(int k=0;k<3;k++)if(t[ix[i+k]]!=g){t[ix[i+k]]=g;c++;m++;}}free(t);return m;}
// Forsyth
static float sc(int pos,int val){if(!val)return -1;float s=0;if(pos>=0){if(pos<3)s=.75f;else s=powf(1.f-(pos-3)/29.f,1.5f);}return s+2.f*powf(val,-.5f);}
static void forsyth(const u32*ix,u32 n,u32 nv,u32*out){u32 T=n/3;u32*val=calloc(nv,4),*off=calloc(nv+1,4),*adj=malloc(n*4),*fill=calloc(nv,4);int*pos=malloc(nv*4);float*vs=malloc(nv*4),*ts=malloc(T*4);char*done=calloc(T,1);
 for(u32 i=0;i<T*3;i++)val[ix[i]]++;for(u32 v=0;v<nv;v++){off[v+1]=off[v]+val[v];pos[v]=-1;}for(u32 i=0;i<T*3;i++)adj[off[ix[i]]+fill[ix[i]]++]=i/3;for(u32 v=0;v<nv;v++)vs[v]=sc(-1,val[v]);
 for(u32 t=0;t<T;t++)ts[t]=vs[ix[3*t]]+vs[ix[3*t+1]]+vs[ix[3*t+2]];u32 c[40];int k=0;u32 next=0,o=0;long best=-1;for(u32 r=0;r<T;r++){if(best<0){while(next<T&&done[next])next++;best=next;}
  u32 t=best;done[t]=1;u32 nc[40];int q=0;for(int j=0;j<3;j++){u32 v=ix[3*t+j];out[o++]=v;int dup=0;for(int a=0;a<q;a++)dup|=nc[a]==v;if(!dup)nc[q++]=v;for(u32 a=off[v];a<off[v]+val[v];a++)if(adj[a]==t){adj[a]=adj[off[v]+val[v]-1];val[v]--;break;}}
  for(int a=0;a<k;a++){int dup=0;for(int b=0;b<3&&b<q;b++)dup|=nc[b]==c[a];if(!dup)nc[q++]=c[a];}
  for(int a=0;a<q;a++){pos[nc[a]]=a<32?a:-1;vs[nc[a]]=sc(pos[nc[a]],val[nc[a]]);}k=q>32?32:q;memcpy(c,nc,k*4);best=-1;float bs=-1;for(int a=0;a<q;a++){u32 v=nc[a];for(u32 b=off[v];b<off[v]+val[v];b++){u32 x=adj[b];ts[x]=vs[ix[3*x]]+vs[ix[3*x+1]]+vs[ix[3*x+2]];if(ts[x]>bs){bs=ts[x];best=x;}}}}
 free(val);free(off);free(adj);free(fill);free(pos);free(vs);free(ts);free(done);}
static Ent*E;static int ne;
static Ent*get(const char*dir,const char*name,int bits){for(int i=0;i<ne;i++)if(!strcmp(E[i].name,name))return &E[i];char p[400];snprintf(p,400,"%s/%s",dir,name);FILE*f=fopen(p,"rb");if(!f)return 0;fseek(f,0,2);long b=ftell(f);rewind(f);u32 n=b/(bits/8),*ix=malloc(n*4+4);if(bits==32){if(!fread(ix,4,n,f)&&n)return 0;}else{uint16_t*s=malloc(b);if(!fread(s,2,n,f)&&n)return 0;for(u32 i=0;i<n;i++)ix[i]=s[i];free(s);}fclose(f);
 u32 mx=0;for(u32 i=0;i<n;i++)if(ix[i]>mx)mx=ix[i];if(mx>4000000){free(ix);return 0;}u32 nv=mx+1;E=realloc(E,(ne+1)*sizeof*E);Ent*e=&E[ne++];memset(e,0,sizeof*e);strcpy(e->name,name);e->n=n;e->tris=n/3;char*u=calloc(nv,1);for(u32 i=0;i<n;i++)if(!u[ix[i]]){u[ix[i]]=1;e->uniq++;}free(u);
 for(int i=0;i<5;i++){e->fifo[i]=fifo(ix,n,nv,SZ[i]);e->lru[i]=lru(ix,n,SZ[i]);}e->batch[0]=batch(ix,n,nv,32);e->batch[1]=batch(ix,n,nv,64);e->batch[2]=batch(ix,n,nv,128);u32*o=malloc(n*4+12);forsyth(ix,n,nv,o);e->opt[0]=fifo(o,e->tris*3,nv,16);e->opt[1]=fifo(o,e->tris*3,nv,32);e->opt[2]=batch(o,e->tris*3,nv,64);free(o);free(ix);return e;}
int main(int c,char**v){char p[400],l[600];snprintf(p,400,"%s/draws.txt",v[1]);int want=c>2?atoi(v[2]):1;FILE*f=fopen(p,"r");double T=0,U=0,F[5]={0},L[5]={0},B[3]={0},O[3]={0},I=0;int d=0,z=0,strip=0;typedef struct{char k[40];double t,u,f;int d;}K;static K ks[64];int nk=0;
 while(fgets(l,600,f)){int fr,bits;unsigned long long vs,ps,a;u32 w,h,co,pr,n,in,fi,ba;if(sscanf(l,"%d %llx %llx %ux%u:%u prim %u %llx %d count %u instances %u first %u base %u",&fr,&vs,&ps,&w,&h,&co,&pr,&a,&bits,&n,&in,&fi,&ba)!=13||fr!=want)continue;d++;if(!n||!in){z++;continue;}if(pr!=4){strip++;continue;}char nm[200];snprintf(nm,200,"%llx_%u_%u.i%d",a,fi,n,bits);Ent*e=get(v[1],nm,bits);if(!e)continue;
  T+=e->tris*(double)in;U+=e->uniq*(double)in;I+=n*(double)in;for(int i=0;i<5;i++){F[i]+=e->fifo[i]*(double)in;L[i]+=e->lru[i]*(double)in;}for(int i=0;i<3;i++){B[i]+=e->batch[i]*(double)in;O[i]+=e->opt[i]*(double)in;}
  char k[40];snprintf(k,40,"%ux%u:%u",w,h,co);int i=0;for(;i<nk&&strcmp(ks[i].k,k);i++);if(i==nk&&nk<64)strcpy(ks[nk++].k,k);ks[i].t+=e->tris*(double)in;ks[i].u+=e->uniq*(double)in;ks[i].f+=e->fifo[1]*(double)in;ks[i].d++;}
 printf("%d draws (%d empty, %d not lists), %d ranges; %.0fk triangles, %.0fk different vertices (%.2f per triangle)\n",d,z,strip,ne,T/1e3,U/1e3,U/T);for(int i=0;i<5;i++)printf("cache %2d: FIFO %.2f  LRU %.2f\n",SZ[i],F[i]/T,L[i]/T);printf("new batch after 32/64/128 vertices: %.2f %.2f %.2f\nreordered: FIFO16 %.2f FIFO32 %.2f batch64 %.2f\n",B[0]/T,B[1]/T,B[2]/T,O[0]/T,O[1]/T,O[2]/T);
 for(int i=0;i<nk;i++)printf("%-14s %5d draws %7.0fk triangles  different %.2f  FIFO16 %.2f\n",ks[i].k,ks[i].d,ks[i].t/1e3,ks[i].u/ks[i].t,ks[i].f/ks[i].t);}
