// gpc.c: Vulkan layer that reads the GPU's own counters (VK_KHR_performance_query; Turnip: TU_DEBUG=perfc)
// around every command buffer, or around every render pass and every run of dispatches of one shader.
//   GPC_MODE=cmdbuf|pass  GPC_OUT=<file>  GPC_GO=<file: counts only while it exists>  GPC_EVERY=<frames, 60>
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>
#include <vulkan/vk_layer.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <dlfcn.h>
#define EXPORT __attribute__((visibility("default")))
#define MAXC 96
#define QUERIES 12288
#define KEYS 4096
static PFN_vkGetInstanceProcAddr gipa; static PFN_vkGetDeviceProcAddr gdpa;
static VkInstance inst; static VkDevice dev; static VkQueryPool pool;
static uint32_t nc; static VkPerformanceCounterKHR cnt[MAXC]; static VkPerformanceCounterDescriptionKHR desc[MAXC];
static int by_pass, by_draw, every=60; static volatile int active; static const char*out_path,*go_path;
static pthread_mutex_t mx=PTHREAD_MUTEX_INITIALIZER;
static struct Key{char name[176];double sum[MAXC];double clocks;uint64_t n,calls,groups;}keys[KEYS]; static int nkeys;
static int slot_key[QUERIES]; static uint32_t next_q; static uint64_t frames,lost; static int clock_index=-1;
#define NAMES 65536
static struct{uint64_t h;char name[128];}names[NAMES];
enum{NONE,PASS,CS,COPY};typedef struct{VkCommandBuffer cb;int q,kind,key;VkPipeline cs,gfx;char in[48];int rendering;}State; static State st[256];
#define F(n) static PFN_vk##n p##n;
F(CreateQueryPool)F(ResetQueryPool)F(GetQueryPoolResults)F(CmdBeginQuery)F(CmdEndQuery)F(BeginCommandBuffer)F(EndCommandBuffer)F(CmdBeginRendering)F(CmdEndRendering)F(CmdBindPipeline)F(CmdDispatch)F(CmdDispatchIndirect)F(QueuePresentKHR)F(AcquireProfilingLockKHR)F(QueueWaitIdle)F(SetDebugUtilsObjectNameEXT)F(CmdCopyBuffer)F(CmdCopyImage)F(CmdCopyBufferToImage)F(CmdCopyImageToBuffer)F(CmdFillBuffer)F(CmdUpdateBuffer)F(CmdDraw)F(CmdDrawIndexed)F(CmdDrawIndirect)F(CmdDrawIndexedIndirect)
static State*state(VkCommandBuffer cb){for(int i=0;i<256;i++){if(st[i].cb==cb)return&st[i];if(!st[i].cb){VkCommandBuffer no=0;if(__atomic_compare_exchange_n(&st[i].cb,&no,cb,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST)){st[i].q=-1;return&st[i];}if(no==cb)return&st[i];}}return&st[255];}
static int key_of(const char*s){for(int i=0;i<nkeys;i++)if(!strcmp(keys[i].name,s))return i;if(nkeys==KEYS)return KEYS-1;snprintf(keys[nkeys].name,sizeof keys[0].name,"%s",s);return nkeys++;}
static double value(const VkPerformanceCounterResultKHR*r,int i){switch(cnt[i].storage){case VK_PERFORMANCE_COUNTER_STORAGE_INT32_KHR:return r->int32;case VK_PERFORMANCE_COUNTER_STORAGE_INT64_KHR:return r->int64;case VK_PERFORMANCE_COUNTER_STORAGE_UINT32_KHR:return r->uint32;case VK_PERFORMANCE_COUNTER_STORAGE_UINT64_KHR:return r->uint64;case VK_PERFORMANCE_COUNTER_STORAGE_FLOAT32_KHR:return r->float32;default:return r->float64;}}
static int ratio(int i){const char*s=desc[i].name;return cnt[i].unit==VK_PERFORMANCE_COUNTER_UNIT_PERCENTAGE_KHR||strchr(s,'%')||strstr(s,"Avg")||strstr(s,"Average")||strstr(s,"/")||strstr(s,"per ");}
static void collect(uint32_t q){if(slot_key[q]<0)return;VkPerformanceCounterResultKHR r[MAXC];if(pGetQueryPoolResults(dev,pool,q,1,sizeof r,r,sizeof(r[0])*nc,0)==VK_SUCCESS){struct Key*k=&keys[slot_key[q]];double c=clock_index>=0?value(&r[clock_index],clock_index):1;for(uint32_t i=0;i<nc;i++){double v=value(&r[i],i);if(v!=v||v>1e18||v<0)v=0;k->sum[i]+=ratio(i)?v*c:v;}k->clocks+=c;k->n++;}else lost++;slot_key[q]=-1;}
static void begin(VkCommandBuffer cb,State*s,const char*name,int kind){pthread_mutex_lock(&mx);uint32_t q=next_q++%QUERIES;collect(q);pResetQueryPool(dev,pool,q,1);s->key=slot_key[q]=key_of(name);pthread_mutex_unlock(&mx);s->q=q;s->kind=kind;pCmdBeginQuery(cb,pool,q,0);}
static void add(State*s,uint64_t groups){if(s->q>=0){keys[s->key].calls++;keys[s->key].groups+=groups;}}
static void end(VkCommandBuffer cb,State*s){if(s->q>=0){pCmdEndQuery(cb,pool,s->q);s->q=-1;s->kind=NONE;}}
static VKAPI_ATTR VkResult VKAPI_CALL xBeginCommandBuffer(VkCommandBuffer cb,const VkCommandBufferBeginInfo*i){VkResult r=pBeginCommandBuffer(cb,i);State*s=state(cb);s->q=-1;s->cs=0;if(active&&!by_pass)begin(cb,s,"command buffers",NONE);return r;}
static VKAPI_ATTR VkResult VKAPI_CALL xEndCommandBuffer(VkCommandBuffer cb){end(cb,state(cb));return pEndCommandBuffer(cb);}
static VKAPI_ATTR void VKAPI_CALL xCmdBeginRendering(VkCommandBuffer cb,const VkRenderingInfo*i){State*s=state(cb);if(by_pass){end(cb,s);if(active){char t[96];int c=0;for(uint32_t k=0;k<i->colorAttachmentCount;k++)c+=i->pColorAttachments[k].imageView!=0;snprintf(t,sizeof t,"pass %ux%u colours %d depth %d",i->renderArea.extent.width,i->renderArea.extent.height,c,i->pDepthAttachment&&i->pDepthAttachment->imageView);snprintf(s->in,sizeof s->in,"%ux%u c%d",i->renderArea.extent.width,i->renderArea.extent.height,c);s->gfx=0;s->rendering=1;begin(cb,s,t,PASS);}}pCmdBeginRendering(cb,i);}
static VKAPI_ATTR void VKAPI_CALL xCmdEndRendering(VkCommandBuffer cb){if(by_draw){State*s=state(cb);if(s->rendering)end(cb,s);s->rendering=0;}pCmdEndRendering(cb);if(by_pass)end(cb,state(cb));}
static const char*name_of(uint64_t h){for(uint32_t i=(h>>4)*2654435761u%NAMES,n=0;n<64;n++,i=(i+1)%NAMES)if(names[i].h==h)return names[i].name;return"?";}
// GPC_SIZES=<our driver>: bytes of machine code of the pixel (f), vertex (v) or compute shader (c) behind the name
static uint32_t code_size(uint64_t p,int stage){static uint32_t(*get)(VkPipeline,uint32_t,uint64_t*);static int tried;if(!tried){tried=1;const char*e=getenv("GPC_SIZES");void*l=e?dlopen(e,RTLD_NOW):0;if(l)get=(void*)dlsym(l,"tlou2_shader_code");}uint64_t at;return get?get((VkPipeline)p,stage,&at):0;}
static VKAPI_ATTR VkResult VKAPI_CALL xSetDebugUtilsObjectNameEXT(VkDevice d,const VkDebugUtilsObjectNameInfoEXT*i){if(i->objectType==VK_OBJECT_TYPE_PIPELINE&&i->pObjectName){uint64_t h=i->objectHandle;pthread_mutex_lock(&mx);for(uint32_t k=(h>>4)*2654435761u%NAMES,n=0;n<64;n++,k=(k+1)%NAMES)if(!names[k].h||names[k].h==h){names[k].h=h;uint32_t c=code_size(h,5),v=code_size(h,0),x=code_size(h,4);char z[48]="";if(c)snprintf(z,sizeof z," [c %u]",c);else if(v)snprintf(z,sizeof z," [f %u v %u]",x,v);snprintf(names[k].name,128,"%s%s",i->pObjectName,z);break;}pthread_mutex_unlock(&mx);}return pSetDebugUtilsObjectNameEXT?pSetDebugUtilsObjectNameEXT(d,i):VK_SUCCESS;}
static VKAPI_ATTR void VKAPI_CALL xCmdBindPipeline(VkCommandBuffer cb,VkPipelineBindPoint b,VkPipeline p){if(b==VK_PIPELINE_BIND_POINT_COMPUTE&&by_pass){State*s=state(cb);if(s->cs!=p){end(cb,s);s->cs=p;}}pCmdBindPipeline(cb,b,p);if(b==VK_PIPELINE_BIND_POINT_GRAPHICS&&by_draw&&active){State*s=state(cb);if(s->rendering&&s->gfx!=p){char t[176];snprintf(t,sizeof t,"draws %s %s",s->in,name_of((uint64_t)p));end(cb,s);begin(cb,s,t,PASS);s->gfx=p;}}}
static void before_dispatch(VkCommandBuffer cb,uint64_t groups){State*s=state(cb);if(by_pass&&s->kind==COPY)end(cb,s);if(by_pass&&active&&s->q<0){char t[96];snprintf(t,sizeof t,"cs %s",name_of((uint64_t)s->cs));begin(cb,s,t,CS);}add(s,groups);}
static void before_copy(VkCommandBuffer cb,const char*what,uint32_t w,uint32_t h,uint32_t n){State*s=state(cb);char t[96];if(w)snprintf(t,sizeof t,"copies %s %ux%u",what,w,h);else snprintf(t,sizeof t,"copies %s",what);if(by_pass&&(s->kind==CS||s->kind==COPY&&s->q>=0&&strcmp(keys[s->key].name,t)))end(cb,s);if(by_pass&&active&&s->q<0)begin(cb,s,t,COPY);add(s,n);}
static VKAPI_ATTR void VKAPI_CALL xCmdDispatch(VkCommandBuffer cb,uint32_t x,uint32_t y,uint32_t z){before_dispatch(cb,(uint64_t)x*y*z);pCmdDispatch(cb,x,y,z);}
static VKAPI_ATTR void VKAPI_CALL xCmdDispatchIndirect(VkCommandBuffer cb,VkBuffer b,VkDeviceSize o){before_dispatch(cb,0);pCmdDispatchIndirect(cb,b,o);}
#define HOOK(n,W,P,A) static VKAPI_ATTR void VKAPI_CALL x##n P{W;p##n A;}
HOOK(CmdCopyBuffer,before_copy(cb,"memory",0,0,n),(VkCommandBuffer cb,VkBuffer a,VkBuffer b,uint32_t n,const VkBufferCopy*r),(cb,a,b,n,r))
HOOK(CmdCopyImage,before_copy(cb,"image to image",r->extent.width,r->extent.height,n),(VkCommandBuffer cb,VkImage a,VkImageLayout la,VkImage b,VkImageLayout lb,uint32_t n,const VkImageCopy*r),(cb,a,la,b,lb,n,r))
HOOK(CmdCopyBufferToImage,before_copy(cb,"memory to image",r->imageExtent.width,r->imageExtent.height,n),(VkCommandBuffer cb,VkBuffer a,VkImage b,VkImageLayout l,uint32_t n,const VkBufferImageCopy*r),(cb,a,b,l,n,r))
HOOK(CmdCopyImageToBuffer,before_copy(cb,"image to memory",r->imageExtent.width,r->imageExtent.height,n),(VkCommandBuffer cb,VkImage a,VkImageLayout l,VkBuffer b,uint32_t n,const VkBufferImageCopy*r),(cb,a,l,b,n,r))
HOOK(CmdFillBuffer,before_copy(cb,"fill",0,0,1),(VkCommandBuffer cb,VkBuffer b,VkDeviceSize o,VkDeviceSize z,uint32_t v),(cb,b,o,z,v))
HOOK(CmdUpdateBuffer,before_copy(cb,"small writes",0,0,1),(VkCommandBuffer cb,VkBuffer b,VkDeviceSize o,VkDeviceSize z,const void*v),(cb,b,o,z,v))
HOOK(CmdDraw,add(state(cb),v),(VkCommandBuffer cb,uint32_t v,uint32_t i,uint32_t fv,uint32_t fi),(cb,v,i,fv,fi))
HOOK(CmdDrawIndexed,add(state(cb),n),(VkCommandBuffer cb,uint32_t n,uint32_t i,uint32_t f,int32_t o,uint32_t fi),(cb,n,i,f,o,fi))
HOOK(CmdDrawIndirect,add(state(cb),0),(VkCommandBuffer cb,VkBuffer b,VkDeviceSize o,uint32_t n,uint32_t t),(cb,b,o,n,t))
HOOK(CmdDrawIndexedIndirect,add(state(cb),0),(VkCommandBuffer cb,VkBuffer b,VkDeviceSize o,uint32_t n,uint32_t t),(cb,b,o,n,t))
static void print(void){FILE*f=fopen(out_path,"a");if(!f)return;fprintf(f,"== %llu frames, %llu results lost\n",(unsigned long long)frames,(unsigned long long)lost);double all=0;for(int k=0;k<nkeys;k++)all+=keys[k].clocks;
 fprintf(f,"keys\tn\tcalls\tgroups\tMcycles");for(uint32_t i=0;i<nc;i++)fprintf(f,"\t%s",desc[i].name);fprintf(f,"\n");
 for(int k=0;k<nkeys;k++)if(keys[k].n){fprintf(f,"%s\t%.1f\t%.1f\t%.1f\t%.3f",keys[k].name,(double)keys[k].n/frames,(double)keys[k].calls/frames,(double)keys[k].groups/frames,keys[k].clocks*1e-6/frames);for(uint32_t i=0;i<nc;i++)fprintf(f,"\t%.6g",ratio(i)?keys[k].sum[i]/(keys[k].clocks>0?keys[k].clocks:1):keys[k].sum[i]/frames);fprintf(f,"\n");memset(keys[k].sum,0,sizeof keys[k].sum);keys[k].clocks=0;keys[k].n=0;keys[k].calls=keys[k].groups=0;}
 fclose(f);frames=0;lost=0;}
static VKAPI_ATTR VkResult VKAPI_CALL xQueuePresentKHR(VkQueue q,const VkPresentInfoKHR*i){static int was,settle;pthread_mutex_lock(&mx);int now=pool&&!access(go_path,F_OK);if(now&&!was){settle=6;}was=now;active=now;if(now){if(settle){if(!--settle){for(int k=0;k<nkeys;k++){memset(keys[k].sum,0,sizeof keys[k].sum);keys[k].clocks=0;keys[k].n=0;keys[k].calls=keys[k].groups=0;}frames=0;lost=0;}}else if(++frames==every)print();}pthread_mutex_unlock(&mx);return pQueuePresentKHR(q,i);}
// For small programs without pictures: GPC_ALWAYS=<n>: prints after n calls of vkQueueWaitIdle
static VKAPI_ATTR VkResult VKAPI_CALL xQueueWaitIdle(VkQueue q){VkResult r=pQueueWaitIdle(q);const char*e=getenv("GPC_ALWAYS");static int n;if(e&&pool){pthread_mutex_lock(&mx);for(uint32_t i=0;i<QUERIES;i++)collect(i);if(++n==atoi(e)){frames=1;print();n=0;}pthread_mutex_unlock(&mx);}return r;}
static VKAPI_ATTR VkResult VKAPI_CALL xCreateInstance(const VkInstanceCreateInfo*ci,const VkAllocationCallbacks*a,VkInstance*o){VkLayerInstanceCreateInfo*l=(void*)ci->pNext;while(l&&!(l->sType==VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO&&l->function==VK_LAYER_LINK_INFO))l=(void*)l->pNext;if(!l)return VK_ERROR_INITIALIZATION_FAILED;gipa=l->u.pLayerInfo->pfnNextGetInstanceProcAddr;l->u.pLayerInfo=l->u.pLayerInfo->pNext;PFN_vkCreateInstance f=(void*)gipa(0,"vkCreateInstance");VkResult r=f(ci,a,o);if(!r)inst=*o;return r;}
static VKAPI_ATTR VkResult VKAPI_CALL xCreateDevice(VkPhysicalDevice pd,const VkDeviceCreateInfo*ci,const VkAllocationCallbacks*a,VkDevice*o){
 VkLayerDeviceCreateInfo*l=(void*)ci->pNext;while(l&&!(l->sType==VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO&&l->function==VK_LAYER_LINK_INFO))l=(void*)l->pNext;if(!l)return VK_ERROR_INITIALIZATION_FAILED;PFN_vkGetInstanceProcAddr g=l->u.pLayerInfo->pfnNextGetInstanceProcAddr;gdpa=l->u.pLayerInfo->pfnNextGetDeviceProcAddr;l->u.pLayerInfo=l->u.pLayerInfo->pNext;PFN_vkCreateDevice f=(void*)g(inst,"vkCreateDevice");
 PFN_vkEnumerateDeviceExtensionProperties en=(void*)g(inst,"vkEnumerateDeviceExtensionProperties");static VkExtensionProperties ep[512];uint32_t ne=512;en(pd,0,&ne,ep);int has=0;for(uint32_t i=0;i<ne;i++)has|=!strcmp(ep[i].extensionName,"VK_KHR_performance_query");
 VkDeviceCreateInfo c=*ci;const char*ex[256];VkPhysicalDevicePerformanceQueryFeaturesKHR pf={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PERFORMANCE_QUERY_FEATURES_KHR,(void*)ci->pNext,1,0};if(has&&ci->enabledExtensionCount<255){memcpy(ex,ci->ppEnabledExtensionNames,ci->enabledExtensionCount*sizeof*ex);ex[ci->enabledExtensionCount]="VK_KHR_performance_query";c.enabledExtensionCount++;c.ppEnabledExtensionNames=ex;c.pNext=&pf;}
 VkResult r=f(pd,&c,a,o);if(r)return r;dev=*o;
#define G(n) p##n=(void*)gdpa(dev,"vk" #n);
 G(CreateQueryPool)G(ResetQueryPool)G(GetQueryPoolResults)G(CmdBeginQuery)G(CmdEndQuery)G(BeginCommandBuffer)G(EndCommandBuffer)G(CmdBeginRendering)G(CmdEndRendering)G(CmdBindPipeline)G(CmdDispatch)G(CmdDispatchIndirect)G(QueuePresentKHR)G(QueueWaitIdle)G(CmdCopyBuffer)G(CmdCopyImage)G(CmdCopyBufferToImage)G(CmdCopyImageToBuffer)G(CmdFillBuffer)G(CmdUpdateBuffer)G(CmdDraw)G(CmdDrawIndexed)G(CmdDrawIndirect)G(CmdDrawIndexedIndirect)G(AcquireProfilingLockKHR)G(SetDebugUtilsObjectNameEXT)
 if(!pCmdBeginRendering){pCmdBeginRendering=(void*)gdpa(dev,"vkCmdBeginRenderingKHR");pCmdEndRendering=(void*)gdpa(dev,"vkCmdEndRenderingKHR");}
 const char*e=getenv("GPC_MODE");by_pass=e&&!strcmp(e,"pass");by_draw=getenv("GPC_MODE")&&!strcmp(getenv("GPC_MODE"),"draw");if(by_draw)by_pass=1;e=getenv("GPC_EVERY");if(e)every=atoi(e);out_path=getenv("GPC_OUT")?:"/var/tmp/gpc.txt";go_path=getenv("GPC_GO")?:"/var/tmp/gpc.go";for(int i=0;i<QUERIES;i++)slot_key[i]=-1;
 fprintf(stderr,"[gpc] performance queries: %s\n",has?"yes":"no");if(!has)return r;
 PFN_vkEnumeratePhysicalDeviceQueueFamilyPerformanceQueryCountersKHR ec=(void*)g(inst,"vkEnumeratePhysicalDeviceQueueFamilyPerformanceQueryCountersKHR");if(!ec)return r;nc=MAXC;for(int i=0;i<MAXC;i++){cnt[i].sType=VK_STRUCTURE_TYPE_PERFORMANCE_COUNTER_KHR;desc[i].sType=VK_STRUCTURE_TYPE_PERFORMANCE_COUNTER_DESCRIPTION_KHR;}
 VkResult q=ec(pd,0,&nc,cnt,desc);uint32_t idx[MAXC];for(uint32_t i=0;i<nc;i++){idx[i]=i;if(!strcmp(desc[i].name,"Clocks"))clock_index=i;}
 VkAcquireProfilingLockInfoKHR al={VK_STRUCTURE_TYPE_ACQUIRE_PROFILING_LOCK_INFO_KHR,0,0,1000000000};VkResult k=pAcquireProfilingLockKHR(dev,&al);
 VkQueryPoolPerformanceCreateInfoKHR pi={VK_STRUCTURE_TYPE_QUERY_POOL_PERFORMANCE_CREATE_INFO_KHR,0,0,nc,idx};VkQueryPoolCreateInfo qi={VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,&pi,0,VK_QUERY_TYPE_PERFORMANCE_QUERY_KHR,QUERIES};VkResult z=pCreateQueryPool(dev,&qi,0,&pool);if(z)pool=0;
 if(getenv("GPC_ALWAYS"))active=pool!=0;fprintf(stderr,"[gpc] %u counters (%d), clock %d, lock %d, pool %d, mode %s\n",nc,q,clock_index,k,z,by_pass?"pass":"cmdbuf");return r;}
static struct{const char*n;void*f;}tab[]={
#define T(n) {"vk" #n,(void*)x##n},
 T(BeginCommandBuffer)T(EndCommandBuffer)T(CmdBeginRendering)T(CmdEndRendering)T(CmdBindPipeline)T(CmdDispatch)T(CmdDispatchIndirect)T(QueuePresentKHR)T(QueueWaitIdle)T(CmdCopyBuffer)T(CmdCopyImage)T(CmdCopyBufferToImage)T(CmdCopyImageToBuffer)T(CmdFillBuffer)T(CmdUpdateBuffer)T(CmdDraw)T(CmdDrawIndexed)T(CmdDrawIndirect)T(CmdDrawIndexedIndirect)T(SetDebugUtilsObjectNameEXT){"vkCmdBeginRenderingKHR",(void*)xCmdBeginRendering},{"vkCmdEndRenderingKHR",(void*)xCmdEndRendering}};
EXPORT VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL gpc_GetDeviceProcAddr(VkDevice d,const char*n){if(!strcmp(n,"vkGetDeviceProcAddr"))return(void*)gpc_GetDeviceProcAddr;for(unsigned i=0;i<sizeof tab/sizeof*tab;i++)if(!strcmp(tab[i].n,n))return tab[i].f;return gdpa?gdpa(d,n):0;}
EXPORT VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL gpc_GetInstanceProcAddr(VkInstance i,const char*n){if(!strcmp(n,"vkGetInstanceProcAddr"))return(void*)gpc_GetInstanceProcAddr;if(!strcmp(n,"vkCreateInstance"))return(void*)xCreateInstance;if(!strcmp(n,"vkCreateDevice"))return(void*)xCreateDevice;if(!strcmp(n,"vkGetDeviceProcAddr"))return(void*)gpc_GetDeviceProcAddr;for(unsigned k=0;k<sizeof tab/sizeof*tab;k++)if(!strcmp(tab[k].n,n))return tab[k].f;return gipa?gipa(i,n):0;}
