// ir.c <file.spv> [subgroup size]: creates the compute pipeline of a cached shader, so that the driver can print its machine code (IR3_SHADER_DEBUG=cs,disasm)
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CK(x) do{VkResult r=(x);if(r){printf("%s = %d\n",#x,r);exit(1);}}while(0)
int main(int ac,char**av){FILE*h=fopen(av[1],"rb");fseek(h,0,2);long n=ftell(h);rewind(h);uint32_t*w=malloc(n);if(fread(w,1,n,h)!=n)return 2;n/=4;
 // types and decorations of the resources
 static struct{int op,a,b,c;}id[1<<20];static int bind[1<<20],has[1<<20],blockish[1<<20];char entry[64]="main";
 VkDescriptorSetLayoutBinding lb[512];uint32_t nb=0;
 for(long i=5;i<n;i+=w[i]>>16){int op=w[i]&0xffff;if(op==15)snprintf(entry,64,"%s",(char*)&w[i+3]);if(op==71&&w[i+2]==33){bind[w[i+1]]=w[i+3];has[w[i+1]]=1;}if(op==71&&w[i+2]==3)blockish[w[i+1]]=1;
  if(op==25)id[w[i+1]].op=25,id[w[i+1]].a=w[i+7],id[w[i+1]].b=w[i+3];if(op==26||op==27)id[w[i+1]].op=op;if(op==30)id[w[i+1]].op=30;if(op==28||op==29)id[w[i+1]].op=op,id[w[i+1]].a=w[i+2],id[w[i+1]].b=op==28?w[i+3]:0;if(op==32)id[w[i+1]].op=32,id[w[i+1]].a=w[i+3],id[w[i+1]].b=w[i+2];if(op==43)id[w[i+2]].op=43,id[w[i+2]].a=w[i+3];
  if(op==59&&has[w[i+2]]){int t=id[w[i+1]].a,sc=w[i+3];uint32_t cnt=1;if(id[t].op==28){cnt=id[id[t].b].a;t=id[t].a;}VkDescriptorType d=id[t].op==26?VK_DESCRIPTOR_TYPE_SAMPLER:id[t].op==27?VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER:id[t].op==25?(id[t].b==5?(id[t].a==2?VK_DESCRIPTOR_TYPE_STORAGE_TEXEL_BUFFER:VK_DESCRIPTOR_TYPE_UNIFORM_TEXEL_BUFFER):(id[t].a==2?VK_DESCRIPTOR_TYPE_STORAGE_IMAGE:VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE)):sc==2?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;
   lb[nb++]=(VkDescriptorSetLayoutBinding){bind[w[i+2]],d,cnt,VK_SHADER_STAGE_COMPUTE_BIT};}}
 VkApplicationInfo ai={VK_STRUCTURE_TYPE_APPLICATION_INFO};ai.apiVersion=VK_API_VERSION_1_3;VkInstanceCreateInfo ic={VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ic.pApplicationInfo=&ai;VkInstance in;CK(vkCreateInstance(&ic,0,&in));uint32_t c=1;VkPhysicalDevice pd;vkEnumeratePhysicalDevices(in,&c,&pd);
 VkPhysicalDeviceVulkan13Features f3={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};VkPhysicalDeviceVulkan12Features f2={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES,&f3};VkPhysicalDeviceVulkan11Features f1={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES,&f2};VkPhysicalDeviceFeatures2 f={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,&f1};vkGetPhysicalDeviceFeatures2(pd,&f);f.features.robustBufferAccess=getenv("ROBUST")!=0;
 float q=1;VkDeviceQueueCreateInfo qc={VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,0,0,0,1,&q};const char*ex[]={"VK_KHR_push_descriptor"};VkDeviceCreateInfo dc={VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,&f};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;dc.enabledExtensionCount=1;dc.ppEnabledExtensionNames=ex;VkDevice d;CK(vkCreateDevice(pd,&dc,0,&d));
 VkDescriptorSetLayoutCreateInfo lc={VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,0,VK_DESCRIPTOR_SET_LAYOUT_CREATE_PUSH_DESCRIPTOR_BIT_KHR,nb,lb};VkDescriptorSetLayout dl;CK(vkCreateDescriptorSetLayout(d,&lc,0,&dl));VkPushConstantRange pc={VK_SHADER_STAGE_COMPUTE_BIT,0,128};VkPipelineLayoutCreateInfo pi={VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,0,0,1,&dl,1,&pc};VkPipelineLayout pl;CK(vkCreatePipelineLayout(d,&pi,0,&pl));
 VkShaderModuleCreateInfo mc={VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,0,0,n*4,w};VkShaderModule m;CK(vkCreateShaderModule(d,&mc,0,&m));
 VkPipelineShaderStageRequiredSubgroupSizeCreateInfo rs={VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_REQUIRED_SUBGROUP_SIZE_CREATE_INFO,0,ac>2?atoi(av[2]):64};
 VkComputePipelineCreateInfo cc={VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,0,0,{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,ac>2?&rs:0,0,VK_SHADER_STAGE_COMPUTE_BIT,m,entry,0},pl};VkPipeline p;fprintf(stderr,"%u bindings, entry %s\n",nb,entry);CK(vkCreateComputePipelines(d,0,1,&cc,0,&p));return 0;}
