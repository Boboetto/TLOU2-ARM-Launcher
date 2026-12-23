#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CK(x) do{VkResult r=(x);if(r){printf("%s = %d\n",#x,r);exit(1);}}while(0)
static VkDevice d;static VkPhysicalDevice pd;static VkPipelineLayout pl;static VkDescriptorSetLayout dl;
static VkShaderModule mod(const char*f){FILE*h=fopen(f,"rb");fseek(h,0,2);long n=ftell(h);rewind(h);void*p=malloc(n);fread(p,1,n,h);fclose(h);VkShaderModuleCreateInfo c={VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,0,0,n,p};VkShaderModule m;CK(vkCreateShaderModule(d,&c,0,&m));return m;}
static VkPipeline pipe(const char*f){VkComputePipelineCreateInfo c={VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};c.stage=(VkPipelineShaderStageCreateInfo){VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,0,0,VK_SHADER_STAGE_COMPUTE_BIT,mod(f),"main",0};c.layout=pl;VkPipeline p;CK(vkCreateComputePipelines(d,0,1,&c,0,&p));return p;}

#include <fcntl.h>
#include <sys/ioctl.h>
#include <linux/dma-heap.h>
#include "drm.h"
#include "msm_drm.h"
#define SZ (64u<<20)
static VkBuffer mk(size_t n,int type,int fd){VkExternalMemoryBufferCreateInfo eb={VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO,0,VK_EXTERNAL_MEMORY_HANDLE_TYPE_DMA_BUF_BIT_EXT};VkBufferCreateInfo c={VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,fd>=0?(void*)&eb:0,0,n,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};VkBuffer b;CK(vkCreateBuffer(d,&c,0,&b));VkMemoryRequirements q;vkGetBufferMemoryRequirements(d,b,&q);fprintf(stderr,"mk %zu type %d bits %x size %zu\n",n,type,q.memoryTypeBits,(size_t)q.size);VkImportMemoryFdInfoKHR im={VK_STRUCTURE_TYPE_IMPORT_MEMORY_FD_INFO_KHR,0,VK_EXTERNAL_MEMORY_HANDLE_TYPE_DMA_BUF_BIT_EXT,fd};VkMemoryAllocateInfo a={VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,fd>=0?(void*)&im:0,q.size,type};VkDeviceMemory m;CK(vkAllocateMemory(d,&a,0,&m));CK(vkBindBufferMemory(d,b,m,0));return b;}
static int heapfd(void){int h=open("/dev/dma_heap/system",O_RDWR);struct dma_heap_allocation_data a={.len=SZ,.fd_flags=O_RDWR|O_CLOEXEC};if(h<0||ioctl(h,DMA_HEAP_IOCTL_ALLOC,&a)){perror("heap");exit(1);}return a.fd;}
static int msmfd(int flags){int f=open("/dev/dri/renderD128",O_RDWR);struct drm_msm_gem_new r={.size=SZ,.flags=flags};if(ioctl(f,DRM_IOCTL_MSM_GEM_NEW,&r)){perror("new");exit(1);}struct drm_prime_handle p={.handle=r.handle,.flags=DRM_CLOEXEC|DRM_RDWR};if(ioctl(f,DRM_IOCTL_PRIME_HANDLE_TO_FD,&p)){perror("prime");exit(1);}return p.fd;}
int main(void){VkApplicationInfo ai={VK_STRUCTURE_TYPE_APPLICATION_INFO};ai.apiVersion=VK_API_VERSION_1_3;VkInstanceCreateInfo ic={VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ic.pApplicationInfo=&ai;VkInstance in;CK(vkCreateInstance(&ic,0,&in));uint32_t n=1;vkEnumeratePhysicalDevices(in,&n,&pd);VkPhysicalDeviceProperties pr;vkGetPhysicalDeviceProperties(pd,&pr);
 float q=1;VkDeviceQueueCreateInfo qc={VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,0,0,0,1,&q};const char*ex[]={"VK_KHR_push_descriptor","VK_KHR_external_memory_fd","VK_EXT_external_memory_dma_buf"};VkDeviceCreateInfo dc={VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;dc.enabledExtensionCount=3;dc.ppEnabledExtensionNames=ex;CK(vkCreateDevice(pd,&dc,0,&d));VkQueue Q;vkGetDeviceQueue(d,0,0,&Q);
 PFN_vkCmdPushDescriptorSetKHR push=(void*)vkGetDeviceProcAddr(d,"vkCmdPushDescriptorSetKHR");
 VkDescriptorSetLayoutBinding lb[2]={{0,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT},{1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT}};VkDescriptorSetLayoutCreateInfo lc={VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,0,VK_DESCRIPTOR_SET_LAYOUT_CREATE_PUSH_DESCRIPTOR_BIT_KHR,2,lb};CK(vkCreateDescriptorSetLayout(d,&lc,0,&dl));VkPushConstantRange pc={VK_SHADER_STAGE_COMPUTE_BIT,0,8};VkPipelineLayoutCreateInfo pi={VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,0,0,1,&dl,1,&pc};CK(vkCreatePipelineLayout(d,&pi,0,&pl));

 VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(pd,&mp);
 VkPipeline P=pipe("r.spv");VkBuffer B=mk(1<<16,0,-1);
 VkQueryPoolCreateInfo qi={VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,0,0,VK_QUERY_TYPE_TIMESTAMP,2};VkQueryPool qp;CK(vkCreateQueryPool(d,&qi,0,&qp));VkCommandPoolCreateInfo ci={VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,0,VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT};VkCommandPool cp;CK(vkCreateCommandPool(d,&ci,0,&cp));VkCommandBufferAllocateInfo ca={VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,0,cp,0,1};VkCommandBuffer c;CK(vkAllocateCommandBuffers(d,&ca,&c));
 const char*mn[]={"read in order","read random","write in order"};
 VkBuffer T[8];char name[8][64];int nt=0;
 for(unsigned i=0;i<3;i++){sprintf(name[nt],"driver type %u flags %x",i,mp.memoryTypes[i].propertyFlags);T[nt++]=mk(SZ,i,-1);}
 sprintf(name[nt],"dma-heap (now)");T[nt++]=mk(SZ,0,heapfd());
 sprintf(name[nt],"msm cached coherent");T[nt++]=mk(SZ,0,msmfd(0x080000));
 for(int round=0;round<2;round++)for(int k=0;k<nt;k++){printf("%-28s",name[k]);for(int m=0;m<3;m++){double best=1e9;for(int rep=0;rep<5;rep++){VkCommandBufferBeginInfo bi={VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};vkBeginCommandBuffer(c,&bi);vkCmdResetQueryPool(c,qp,0,2);vkCmdBindPipeline(c,VK_PIPELINE_BIND_POINT_COMPUTE,P);
  VkDescriptorBufferInfo x[2]={{T[k],0,SZ},{B,0,1<<16}};VkWriteDescriptorSet w[2];for(int j=0;j<2;j++)w[j]=(VkWriteDescriptorSet){VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,0,0,j,0,1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,0,&x[j]};push(c,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,2,w);uint32_t pv[2]={m,SZ/16};vkCmdPushConstants(c,pl,VK_SHADER_STAGE_COMPUTE_BIT,0,8,pv);
  VkMemoryBarrier mb={VK_STRUCTURE_TYPE_MEMORY_BARRIER,0,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT};
  vkCmdPipelineBarrier(c,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,0,1,&mb,0,0,0,0);vkCmdWriteTimestamp(c,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,qp,0);
  vkCmdDispatch(c,SZ/256/128/(m==1?4:1),1,1);
  vkCmdPipelineBarrier(c,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,0,1,&mb,0,0,0,0);vkCmdWriteTimestamp(c,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,qp,1);vkEndCommandBuffer(c);VkSubmitInfo si={VK_STRUCTURE_TYPE_SUBMIT_INFO,0,0,0,0,1,&c};CK(vkQueueSubmit(Q,1,&si,0));CK(vkQueueWaitIdle(Q));uint64_t t[2];vkGetQueryPoolResults(d,qp,0,2,16,t,8,VK_QUERY_RESULT_64_BIT);double ms=(t[1]-t[0])*pr.limits.timestampPeriod*1e-6;if(ms<best)best=ms;}
  double bytes=m==1?SZ/4.0:SZ;printf(" %s %6.1f GB/s |",mn[m],bytes/best*1e-6);}printf("\n");}}
