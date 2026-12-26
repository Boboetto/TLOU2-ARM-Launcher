// kq <seconds> <priority 0 none, 1 high> <spinning threads> <how: 0 plain, 1 nice 5, 2 long slice> : a chain of small fills, always eight queued, like the game's; for the gap layer.
#define _GNU_SOURCE
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <time.h>
#include <unistd.h>
#include <sched.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <stdint.h>
#define C(x) do{VkResult r_=(x);if(r_){printf("%s: %d\n",#x,r_);exit(1);}}while(0)
struct attr{uint32_t size,policy;uint64_t flags;int32_t nice;uint32_t prio;uint64_t runtime,deadline,period;uint32_t umin,umax;};
static volatile int stop;static int how;
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
static void*spin(void*a){pid_t t=syscall(SYS_gettid);if(how==1)setpriority(PRIO_PROCESS,t,5);
 if(how==2){struct attr s={.size=sizeof s,.runtime=20000000};if(syscall(SYS_sched_setattr,t,&s,0))perror("slice");}
 // like a game worker: 6 ms of work, 1 ms of rest
 while(!stop){double e=now()+.006;while(now()<e)for(volatile int i=0;i<2000;i++);usleep(1000);}return 0;}
int main(int c,char**v){double secs=atof(v[1]);int prio=atoi(v[2]),n=atoi(v[3]);how=atoi(v[4]);
 VkApplicationInfo ai={VK_STRUCTURE_TYPE_APPLICATION_INFO,.apiVersion=VK_API_VERSION_1_3};VkInstanceCreateInfo ii={VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&ai};VkInstance in;C(vkCreateInstance(&ii,0,&in));
 uint32_t one=1;VkPhysicalDevice pd;vkEnumeratePhysicalDevices(in,&one,&pd);
 float p=1;VkDeviceQueueGlobalPriorityCreateInfoKHR gp={VK_STRUCTURE_TYPE_DEVICE_QUEUE_GLOBAL_PRIORITY_CREATE_INFO_KHR,.globalPriority=VK_QUEUE_GLOBAL_PRIORITY_HIGH_KHR};
 VkDeviceQueueCreateInfo qi={VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.pNext=prio?&gp:0,.queueCount=1,.pQueuePriorities=&p};
 const char*ex[]={"VK_KHR_global_priority","VK_KHR_external_memory_fd","VK_EXT_external_memory_dma_buf"};VkPhysicalDeviceVulkan12Features f={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES,.timelineSemaphore=1,.hostQueryReset=1};
 VkDeviceCreateInfo di={VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.pNext=&f,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.enabledExtensionCount=3,.ppEnabledExtensionNames=ex};VkDevice d;C(vkCreateDevice(pd,&di,0,&d));VkQueue q;vkGetDeviceQueue(d,0,0,&q);
 VkDeviceSize sz=16<<20;VkBufferCreateInfo bi={VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=sz,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT};VkBuffer b;C(vkCreateBuffer(d,&bi,0,&b));VkMemoryRequirements mr;vkGetBufferMemoryRequirements(d,b,&mr);
 VkMemoryAllocateInfo ma={VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=__builtin_ctz(mr.memoryTypeBits)};VkDeviceMemory m;C(vkAllocateMemory(d,&ma,0,&m));vkBindBufferMemory(d,b,m,0);
 VkCommandPoolCreateInfo pi={VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT};VkCommandPool cp;C(vkCreateCommandPool(d,&pi,0,&cp));
 enum{K=32};VkCommandBuffer cb[K];VkCommandBufferAllocateInfo ca={VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=cp,.commandBufferCount=K};C(vkAllocateCommandBuffers(d,&ca,cb));
 VkQueryPool qp;VkQueryPoolCreateInfo qc={VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,.queryType=VK_QUERY_TYPE_TIMESTAMP,.queryCount=2*K};C(vkCreateQueryPool(d,&qc,0,&qp));vkResetQueryPool(d,qp,0,2*K);
 VkPhysicalDeviceProperties pr;vkGetPhysicalDeviceProperties(pd,&pr);
 VkSemaphoreTypeCreateInfo ti={VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO,.semaphoreType=VK_SEMAPHORE_TYPE_TIMELINE};VkSemaphoreCreateInfo si={VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO,.pNext=&ti};VkSemaphore s;C(vkCreateSemaphore(d,&si,0,&s));
 // SHARED=n / PRIVATE=n: so many more blocks of 64 KiB that belong to nobody
 {int sh=getenv("SHARED")?atoi(getenv("SHARED")):0,pv=getenv("PRIVATE")?atoi(getenv("PRIVATE")):0;VkExportMemoryAllocateInfo xi={VK_STRUCTURE_TYPE_EXPORT_MEMORY_ALLOCATE_INFO,.handleTypes=VK_EXTERNAL_MEMORY_HANDLE_TYPE_DMA_BUF_BIT_EXT};
 for(int i=0;i<sh+pv;i++){VkMemoryAllocateInfo m3=ma;m3.allocationSize=65536;m3.pNext=i<sh?&xi:0;VkDeviceMemory x;C(vkAllocateMemory(d,&m3,0,&x));}}
 pthread_t t[64];for(int i=0;i<n;i++)pthread_create(t+i,0,spin,0);
 double t0=now(),work=0,last=0,span0=0,h[6]={0};int hn[6]={0};uint64_t k=0;int depth=getenv("DEPTH")?atoi(getenv("DEPTH")):12;
 while(now()-t0<secs){if(k>=depth){uint64_t w=k-depth+1;VkSemaphoreWaitInfo wi={VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO,.semaphoreCount=1,.pSemaphores=&s,.pValues=&w};vkWaitSemaphores(d,&wi,~0ull);
   uint64_t x[2];int i=(k-depth)%K;C(vkGetQueryPoolResults(d,qp,2*i,2,sizeof x,x,8,VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WAIT_BIT));vkResetQueryPool(d,qp,2*i,2);
   double a=x[0]*pr.limits.timestampPeriod*1e-6,e=x[1]*pr.limits.timestampPeriod*1e-6;if(k>200){if(!span0)span0=a;work+=e-a;if(last){double g=a-last;int j=g<.05?0:g<.5?1:g<1?2:g<3?3:g<6?4:5;h[j]+=g;hn[j]++;}last=e;}}
  // MEM=1: before every eighth submission memory is taken and the last one given back, as an emulator does
  static VkDeviceMemory old;if(getenv("MEM")&&k%8==0){VkMemoryAllocateInfo m2=ma;m2.allocationSize=(VkDeviceSize)atoi(getenv("MEM"))<<20;VkDeviceMemory n2;C(vkAllocateMemory(d,&m2,0,&n2));if(old)vkFreeMemory(d,old,0);old=n2;}
  int i=k%K;VkCommandBufferBeginInfo be={VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};vkBeginCommandBuffer(cb[i],&be);vkCmdWriteTimestamp(cb[i],VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,qp,2*i);
  for(int r=0;r<2;r++){vkCmdFillBuffer(cb[i],b,0,sz,r);VkMemoryBarrier mb={VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT};vkCmdPipelineBarrier(cb[i],VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&mb,0,0,0,0);}
  vkCmdWriteTimestamp(cb[i],VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,qp,2*i+1);vkEndCommandBuffer(cb[i]);
  k++;VkTimelineSemaphoreSubmitInfo tl={VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO,.signalSemaphoreValueCount=1,.pSignalSemaphoreValues=&k};VkSubmitInfo su={VK_STRUCTURE_TYPE_SUBMIT_INFO,.pNext=&tl,.commandBufferCount=1,.pCommandBuffers=&cb[i],.signalSemaphoreCount=1,.pSignalSemaphores=&s};C(vkQueueSubmit(q,1,&su,0));}
 stop=1;for(int i=0;i<n;i++)pthread_join(t[i],0);double span=last-span0;
 printf("priority %d, %d threads, how %d: %d submissions of %.2f ms, work %.1f %%; ms per second in pauses <.05: %.1f, <.5: %.1f (%d), <1: %.1f (%d), <3: %.1f (%d), <6: %.1f (%d), more: %.1f (%d)\n",prio,n,how,(int)k,work/(k-200-depth),100*work/span,h[0]/span*1e3,h[1]/span*1e3,hn[1],h[2]/span*1e3,hn[2],h[3]/span*1e3,hn[3],h[4]/span*1e3,hn[4],h[5]/span*1e3,hn[5]);
 vkDeviceWaitIdle(d);return 0;}
