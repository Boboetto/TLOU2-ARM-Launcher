// gap.c: Vulkan layer that puts a GPU timestamp at the start and the end of every submission and compares them with the
// CPU's clock: how long does the GPU stand still between two submissions, and was the next one there already?
//   GAP_OUT=<file>  GAP_GO=<file: a window of N submissions starts when it appears; it is removed then>
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>
#include <vulkan/vk_layer.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#define EXPORT __attribute__((visibility("default")))
#define N 800
static PFN_vkGetInstanceProcAddr gipa; static PFN_vkGetDeviceProcAddr gdpa; static VkInstance inst; static VkDevice dev; static VkQueryPool pool; static VkCommandBuffer cb[N][2];
#define P(n) static PFN_vk##n p##n;
P(QueueSubmit)P(QueuePresentKHR)P(CreateQueryPool)P(ResetQueryPool)P(GetQueryPoolResults)P(CreateCommandPool)P(AllocateCommandBuffers)P(BeginCommandBuffer)P(EndCommandBuffer)P(CmdWriteTimestamp)
static pthread_mutex_t mx=PTHREAD_MUTEX_INITIALIZER; static int at=-1,wait_for,np; static double t0[N],t1[N],pres[256][2]; static int ncb[N],nw[N]; static float period;
static double now(){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec/1e6;}
static void print(){uint64_t q[N][2];if(pGetQueryPoolResults(dev,pool,0,N*2,sizeof q,q,8,VK_QUERY_RESULT_64_BIT)){fprintf(stderr,"[gap] not ready\n");return;}
 double off=1e18;for(int i=0;i<N;i++){double d=(double)q[i][0]*period/1e6-t0[i];if(d<off)off=d;} // the driver has no common clock here: the quickest start counts as "at once"
 FILE*f=fopen(getenv("GAP_OUT")?:"/var/tmp/gap.txt","a");fprintf(f,"== window\n");for(int i=0;i<N;i++)fprintf(f,"s %.4f %.4f %.4f %.4f %d %d\n",t0[i],t1[i],(double)q[i][0]*period/1e6-off,(double)q[i][1]*period/1e6-off,ncb[i],nw[i]);for(int i=0;i<np;i++)fprintf(f,"p %.4f %.4f\n",pres[i][0],pres[i][1]);fclose(f);fprintf(stderr,"[gap] window written\n");}
static VKAPI_ATTR VkResult VKAPI_CALL xQueueSubmit(VkQueue q,uint32_t n,const VkSubmitInfo*s,VkFence fe){
 static int look;pthread_mutex_lock(&mx);if(at<0&&pool&&++look%16==0){const char*g=getenv("GAP_GO");if(g&&!access(g,F_OK)){unlink(g);pResetQueryPool(dev,pool,0,N*2);at=0;np=0;}}
 int i=-1;if(at>=0&&at<N&&n==1)i=at++;else if(at==N&&++wait_for>100){wait_for=0;print();at=-1;}pthread_mutex_unlock(&mx);
 if(i<0)return pQueueSubmit(q,n,s,fe);
 VkSubmitInfo c=*s;VkCommandBuffer b[64];if(c.commandBufferCount>62)abort();b[0]=cb[i][0];memcpy(b+1,s->pCommandBuffers,c.commandBufferCount*sizeof*b);b[c.commandBufferCount+1]=cb[i][1];ncb[i]=c.commandBufferCount;nw[i]=c.waitSemaphoreCount;c.commandBufferCount+=2;c.pCommandBuffers=b;
 t0[i]=now();VkResult r=pQueueSubmit(q,1,&c,fe);t1[i]=now();return r;}
static VKAPI_ATTR VkResult VKAPI_CALL xQueuePresentKHR(VkQueue q,const VkPresentInfoKHR*p){double a=now();VkResult r=pQueuePresentKHR(q,p);pthread_mutex_lock(&mx);if(at>=0&&at<N&&np<256){pres[np][0]=a;pres[np++][1]=now();}pthread_mutex_unlock(&mx);return r;}
static VKAPI_ATTR VkResult VKAPI_CALL xCreateInstance(const VkInstanceCreateInfo*ci,const VkAllocationCallbacks*a,VkInstance*o){VkLayerInstanceCreateInfo*l=(void*)ci->pNext;while(l&&!(l->sType==VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO&&l->function==VK_LAYER_LINK_INFO))l=(void*)l->pNext;if(!l)return VK_ERROR_INITIALIZATION_FAILED;gipa=l->u.pLayerInfo->pfnNextGetInstanceProcAddr;l->u.pLayerInfo=l->u.pLayerInfo->pNext;PFN_vkCreateInstance f=(void*)gipa(0,"vkCreateInstance");VkResult r=f(ci,a,o);if(!r)inst=*o;return r;}
static VKAPI_ATTR VkResult VKAPI_CALL xCreateDevice(VkPhysicalDevice pd,const VkDeviceCreateInfo*ci,const VkAllocationCallbacks*a,VkDevice*o){
 VkLayerDeviceCreateInfo*l=(void*)ci->pNext;while(l&&!(l->sType==VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO&&l->function==VK_LAYER_LINK_INFO))l=(void*)l->pNext;if(!l)return VK_ERROR_INITIALIZATION_FAILED;PFN_vkGetInstanceProcAddr g=l->u.pLayerInfo->pfnNextGetInstanceProcAddr;gdpa=l->u.pLayerInfo->pfnNextGetDeviceProcAddr;l->u.pLayerInfo=l->u.pLayerInfo->pNext;PFN_vkCreateDevice f=(void*)g(inst,"vkCreateDevice");
 VkDeviceCreateInfo c=*ci;
 VkResult r=f(pd,&c,a,o);if(r)return r;dev=*o;PFN_vkGetPhysicalDeviceProperties gp=(void*)g(inst,"vkGetPhysicalDeviceProperties");VkPhysicalDeviceProperties pr;gp(pd,&pr);period=pr.limits.timestampPeriod;
#define G(n) p##n=(void*)gdpa(dev,"vk" #n);
 G(QueueSubmit)G(QueuePresentKHR)G(CreateQueryPool)G(ResetQueryPool)G(GetQueryPoolResults)G(CreateCommandPool)G(AllocateCommandBuffers)G(BeginCommandBuffer)G(EndCommandBuffer)G(CmdWriteTimestamp)
 if(!pResetQueryPool){fprintf(stderr,"[gap] functions missing\n");return r;}
 VkQueryPoolCreateInfo qi={VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,0,0,VK_QUERY_TYPE_TIMESTAMP,N*2};if(pCreateQueryPool(dev,&qi,0,&pool)){pool=0;return r;}
 VkCommandPoolCreateInfo pi={VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,0,0,ci->pQueueCreateInfos[0].queueFamilyIndex};VkCommandPool cp;pCreateCommandPool(dev,&pi,0,&cp);VkCommandBufferAllocateInfo ai={VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,0,cp,VK_COMMAND_BUFFER_LEVEL_PRIMARY,N*2};if(pAllocateCommandBuffers(dev,&ai,&cb[0][0])){pool=0;return r;}
 VkCommandBufferBeginInfo bi={VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,0,VK_COMMAND_BUFFER_USAGE_SIMULTANEOUS_USE_BIT};for(int i=0;i<N*2;i++){VkCommandBuffer b=cb[i/2][i&1];pBeginCommandBuffer(b,&bi);pCmdWriteTimestamp(b,i&1?VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT:VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,pool,i);pEndCommandBuffer(b);}
 fprintf(stderr,"[gap] ready, period %f\n",period);return r;}
static struct{const char*n;void*f;}tab[]={{"vkQueueSubmit",(void*)xQueueSubmit},{"vkQueuePresentKHR",(void*)xQueuePresentKHR}};
EXPORT VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL gap_GetDeviceProcAddr(VkDevice d,const char*n){if(!strcmp(n,"vkGetDeviceProcAddr"))return(void*)gap_GetDeviceProcAddr;for(unsigned i=0;i<2;i++)if(!strcmp(tab[i].n,n))return tab[i].f;return gdpa?gdpa(d,n):0;}
EXPORT VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL gap_GetInstanceProcAddr(VkInstance i,const char*n){if(!strcmp(n,"vkGetInstanceProcAddr"))return(void*)gap_GetInstanceProcAddr;if(!strcmp(n,"vkCreateInstance"))return(void*)xCreateInstance;if(!strcmp(n,"vkCreateDevice"))return(void*)xCreateDevice;if(!strcmp(n,"vkGetDeviceProcAddr"))return(void*)gap_GetDeviceProcAddr;for(unsigned k=0;k<2;k++)if(!strcmp(tab[k].n,n))return tab[k].f;return gipa?gipa(i,n):0;}
