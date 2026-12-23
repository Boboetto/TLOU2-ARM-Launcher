#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CK(x) do{VkResult r=(x);if(r){printf("%s = %d\n",#x,r);exit(1);}}while(0)
static VkDevice d;static VkPhysicalDevice pd;static VkPipelineLayout pl;static VkDescriptorSetLayout dl;
static VkShaderModule mod(const char*f){FILE*h=fopen(f,"rb");fseek(h,0,2);long n=ftell(h);rewind(h);void*p=malloc(n);fread(p,1,n,h);fclose(h);VkShaderModuleCreateInfo c={VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,0,0,n,p};VkShaderModule m;CK(vkCreateShaderModule(d,&c,0,&m));return m;}
static VkPipeline pipe(const char*f){VkComputePipelineCreateInfo c={VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};c.stage=(VkPipelineShaderStageCreateInfo){VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,0,0,VK_SHADER_STAGE_COMPUTE_BIT,mod(f),"main",0};c.layout=pl;VkPipeline p;CK(vkCreateComputePipelines(d,0,1,&c,0,&p));return p;}
static VkBuffer buf(size_t n){VkBufferCreateInfo c={VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,0,0,n,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};VkBuffer b;CK(vkCreateBuffer(d,&c,0,&b));VkMemoryRequirements q;vkGetBufferMemoryRequirements(d,b,&q);VkMemoryAllocateInfo a={VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,0,q.size,__builtin_ctz(q.memoryTypeBits)};VkDeviceMemory m;CK(vkAllocateMemory(d,&a,0,&m));CK(vkBindBufferMemory(d,b,m,0));return b;}
int main(void){VkApplicationInfo ai={VK_STRUCTURE_TYPE_APPLICATION_INFO};ai.apiVersion=VK_API_VERSION_1_3;VkInstanceCreateInfo ic={VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ic.pApplicationInfo=&ai;VkInstance in;CK(vkCreateInstance(&ic,0,&in));uint32_t n=1;vkEnumeratePhysicalDevices(in,&n,&pd);VkPhysicalDeviceProperties pr;vkGetPhysicalDeviceProperties(pd,&pr);
 float q=1;VkDeviceQueueCreateInfo qc={VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,0,0,0,1,&q};const char*ex[]={"VK_KHR_push_descriptor"};VkDeviceCreateInfo dc={VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;dc.enabledExtensionCount=1;dc.ppEnabledExtensionNames=ex;CK(vkCreateDevice(pd,&dc,0,&d));VkQueue Q;vkGetDeviceQueue(d,0,0,&Q);
 PFN_vkCmdPushDescriptorSetKHR push=(void*)vkGetDeviceProcAddr(d,"vkCmdPushDescriptorSetKHR");
 VkDescriptorSetLayoutBinding lb[2]={{0,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT},{1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT}};VkDescriptorSetLayoutCreateInfo lc={VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,0,VK_DESCRIPTOR_SET_LAYOUT_CREATE_PUSH_DESCRIPTOR_BIT_KHR,2,lb};CK(vkCreateDescriptorSetLayout(d,&lc,0,&dl));VkPushConstantRange pc={VK_SHADER_STAGE_COMPUTE_BIT,0,8};VkPipelineLayoutCreateInfo pi={VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,0,0,1,&dl,1,&pc};CK(vkCreatePipelineLayout(d,&pi,0,&pl));
 VkPipeline P[2]={pipe("a.spv"),pipe("b.spv")};VkBuffer A=buf(2<<20),B=buf(2<<20);
 VkQueryPoolCreateInfo qi={VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,0,0,VK_QUERY_TYPE_TIMESTAMP,2};VkQueryPool qp;CK(vkCreateQueryPool(d,&qi,0,&qp));VkCommandPoolCreateInfo ci={VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,0,VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT};VkCommandPool cp;CK(vkCreateCommandPool(d,&ci,0,&cp));VkCommandBufferAllocateInfo ca={VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,0,cp,0,1};VkCommandBuffer c;CK(vkAllocateCommandBuffers(d,&ca,&c));
 /* does a slow dispatch hold up others that need nothing from it? */
 const char*nm[]={"slow alone","many alone","slow, then many: same pipeline","slow, then many: other pipeline","many, slow, many: other pipeline","slow, then many: barrier","slow, then many of two pipelines"};
 for(int m=0;m<7;m++){double best=1e9;for(int rep=0;rep<6;rep++){VkCommandBufferBeginInfo bi={VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};vkBeginCommandBuffer(c,&bi);vkCmdResetQueryPool(c,qp,0,2);
   #define DS(o) do{VkDescriptorBufferInfo x[2]={{A,(o)*256,1<<20},{B,(o)*256,1<<20}};VkWriteDescriptorSet w[2];for(int k=0;k<2;k++)w[k]=(VkWriteDescriptorSet){VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,0,0,k,0,1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,0,&x[k]};push(c,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,2,w);}while(0)
   VkMemoryBarrier mb={VK_STRUCTURE_TYPE_MEMORY_BARRIER,0,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT};
   #define RUN(p,first,loop,groups) do{uint32_t pv[2]={first,loop};vkCmdBindPipeline(c,VK_PIPELINE_BIND_POINT_COMPUTE,P[p]);vkCmdPushConstants(c,pl,VK_SHADER_STAGE_COMPUTE_BIT,0,8,pv);vkCmdDispatch(c,groups,1,1);}while(0)
   DS(0);vkCmdPipelineBarrier(c,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,0,1,&mb,0,0,0,0);vkCmdWriteTimestamp(c,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,qp,0);
   if(m==4)for(int i=0;i<30;i++)RUN(1,i*16,60,16);
   if(m!=1)RUN(0,0,20000,1);
   if(m==5)vkCmdPipelineBarrier(c,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&mb,0,0,0,0);
   if(m!=0)for(int i=0;i<30;i++){int p=m==1||m==3||m==4?1:m==6?(i/5)&1:0;uint32_t pv[2]={i*16,60};if(i==0||m==6)vkCmdBindPipeline(c,VK_PIPELINE_BIND_POINT_COMPUTE,P[p]);vkCmdPushConstants(c,pl,VK_SHADER_STAGE_COMPUTE_BIT,0,8,pv);vkCmdDispatch(c,16,1,1);}
   vkCmdPipelineBarrier(c,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,0,1,&mb,0,0,0,0);vkCmdWriteTimestamp(c,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,qp,1);vkEndCommandBuffer(c);VkSubmitInfo si={VK_STRUCTURE_TYPE_SUBMIT_INFO,0,0,0,0,1,&c};CK(vkQueueSubmit(Q,1,&si,0));CK(vkQueueWaitIdle(Q));uint64_t t[2];vkGetQueryPoolResults(d,qp,0,2,16,t,8,VK_QUERY_RESULT_64_BIT);double ms=(t[1]-t[0])*pr.limits.timestampPeriod*1e-6;if(ms<best)best=ms;}
  printf("%-36s %7.3f ms\n",nm[m],best);}}
