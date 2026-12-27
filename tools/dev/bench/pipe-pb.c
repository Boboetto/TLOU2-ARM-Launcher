// STAGE=v: the list holds vertex shaders, each compiled into a pipeline without a pixel shader
// pb.c [rounds] < list of pixel shader modules (.spv): how long the driver takes to compile each into a pipeline (MESA_SHADER_CACHE_DISABLE=true), behind a vertex shader that writes eight vec4
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define CK(x) do{VkResult r=(x);if(r){printf("%s = %d\n",#x,r);exit(1);}}while(0)
static double now(){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec*1e-6;}
static struct{int op,a,b,c;}id[1<<20];static int bind[1<<20],has[1<<20];
int main(int ac,char**av){int onlyv=getenv("STAGE")!=0;int rounds=ac>1?atoi(av[1]):1;
 VkApplicationInfo ai={VK_STRUCTURE_TYPE_APPLICATION_INFO};ai.apiVersion=VK_API_VERSION_1_3;VkInstanceCreateInfo ic={VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ic.pApplicationInfo=&ai;VkInstance in;CK(vkCreateInstance(&ic,0,&in));uint32_t c=1;VkPhysicalDevice pd;vkEnumeratePhysicalDevices(in,&c,&pd);
 VkPhysicalDeviceVulkan13Features f3={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};VkPhysicalDeviceVulkan12Features f2={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES,&f3};VkPhysicalDeviceVulkan11Features f1={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES,&f2};VkPhysicalDeviceFeatures2 f={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,&f1};vkGetPhysicalDeviceFeatures2(pd,&f);f.features.robustBufferAccess=getenv("ROBUST")!=0;
 float q=1;VkDeviceQueueCreateInfo qc={VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,0,0,0,1,&q};const char*ex[]={"VK_KHR_push_descriptor"};VkDeviceCreateInfo dc={VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,&f};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;dc.enabledExtensionCount=1;dc.ppEnabledExtensionNames=ex;VkDevice d;CK(vkCreateDevice(pd,&dc,0,&d));
 static uint32_t vw[4096];char vp[512];snprintf(vp,512,"%s",getenv("PASS")?:"work/s/ir/pass.spv");FILE*h=fopen(vp,"rb");long vn=fread(vw,1,sizeof vw,h);fclose(h);VkShaderModuleCreateInfo vc={VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,0,0,vn,vw};VkShaderModule vm;CK(vkCreateShaderModule(d,&vc,0,&vm));
 static char names[4096][256];int count=0;while(count<4096&&fgets(names[count],256,stdin)){names[count][strcspn(names[count],"\n")]=0;count++;}
 double total=0;
 for(int r=0;r<rounds;r++)for(int k=0;k<count;k++){
 h=fopen(names[k],"rb");if(!h)continue;fseek(h,0,2);long n=ftell(h);rewind(h);uint32_t*w=malloc(n);if(fread(w,1,n,h)!=n)return 2;fclose(h);n/=4;
 memset(id,0,w[3]*sizeof id[0]);memset(has,0,w[3]*sizeof has[0]);
 char entry[64]="main";static VkDescriptorSetLayoutBinding lb[512];uint32_t nb=0;
 for(long i=5;i<n;i+=w[i]>>16){int op=w[i]&0xffff;if(op==15)snprintf(entry,64,"%s",(char*)&w[i+3]);if(op==71&&w[i+2]==33){bind[w[i+1]]=w[i+3];has[w[i+1]]=1;}
  if(op==25)id[w[i+1]].op=25,id[w[i+1]].a=w[i+7],id[w[i+1]].b=w[i+3];if(op==26||op==27)id[w[i+1]].op=op;if(op==30)id[w[i+1]].op=30;if(op==28||op==29)id[w[i+1]].op=op,id[w[i+1]].a=w[i+2],id[w[i+1]].b=op==28?w[i+3]:0;if(op==32)id[w[i+1]].op=32,id[w[i+1]].a=w[i+3],id[w[i+1]].b=w[i+2];if(op==43)id[w[i+2]].op=43,id[w[i+2]].a=w[i+3];
  if(op==59&&has[w[i+2]]){int t=id[w[i+1]].a,sc=w[i+3];uint32_t cnt=1;if(id[t].op==28){cnt=id[id[t].b].a;t=id[t].a;}VkDescriptorType d=id[t].op==26?VK_DESCRIPTOR_TYPE_SAMPLER:id[t].op==27?VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER:id[t].op==25?(id[t].b==5?(id[t].a==2?VK_DESCRIPTOR_TYPE_STORAGE_TEXEL_BUFFER:VK_DESCRIPTOR_TYPE_UNIFORM_TEXEL_BUFFER):(id[t].a==2?VK_DESCRIPTOR_TYPE_STORAGE_IMAGE:VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE)):sc==2?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;
   lb[nb++]=(VkDescriptorSetLayoutBinding){bind[w[i+2]],d,cnt,VK_SHADER_STAGE_FRAGMENT_BIT|VK_SHADER_STAGE_VERTEX_BIT};}}
 VkDescriptorSetLayoutCreateInfo lc={VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,0,VK_DESCRIPTOR_SET_LAYOUT_CREATE_PUSH_DESCRIPTOR_BIT_KHR,nb,lb};VkDescriptorSetLayout dl;CK(vkCreateDescriptorSetLayout(d,&lc,0,&dl));VkPushConstantRange pc={VK_SHADER_STAGE_FRAGMENT_BIT|VK_SHADER_STAGE_VERTEX_BIT,0,128};VkPipelineLayoutCreateInfo pi={VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,0,0,1,&dl,1,&pc};VkPipelineLayout pl;CK(vkCreatePipelineLayout(d,&pi,0,&pl));
 VkShaderModuleCreateInfo mc={VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,0,0,n*4,w};VkShaderModule m;CK(vkCreateShaderModule(d,&mc,0,&m));
 int nout=0;for(long i=5;i<n;i+=w[i]>>16)if((w[i]&0xffff)==59&&w[i+3]==3)nout++;if(nout>8)nout=8;
 VkPipelineShaderStageCreateInfo st[2]={{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,0,0,VK_SHADER_STAGE_VERTEX_BIT,vm,"main",0},{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,0,0,VK_SHADER_STAGE_FRAGMENT_BIT,m,entry,0}};
 if(onlyv){nout=0;st[0].module=m;st[0].pName=entry;}
 VkPipelineVertexInputStateCreateInfo vi={VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};VkPipelineInputAssemblyStateCreateInfo ia={VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,0,0,VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};VkViewport vr={0,0,960,540,0,1};VkRect2D sc={{0,0},{960,540}};VkPipelineViewportStateCreateInfo vs={VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,0,0,1,&vr,1,&sc};VkPipelineRasterizationStateCreateInfo ra={VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};ra.lineWidth=1;VkPipelineMultisampleStateCreateInfo ms={VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,0,0,1};VkPipelineDepthStencilStateCreateInfo ds={VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO};VkPipelineColorBlendAttachmentState ba[8]={0};VkFormat fo[8];for(int i=0;i<8;i++)ba[i].colorWriteMask=15,fo[i]=VK_FORMAT_R16G16B16A16_SFLOAT;VkPipelineColorBlendStateCreateInfo bs={VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,0,0,0,0,nout,ba};VkPipelineRenderingCreateInfo rc={VK_STRUCTURE_TYPE_PIPELINE_RENDERING_CREATE_INFO,0,0,nout,fo};
 VkGraphicsPipelineCreateInfo gc={VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,&rc,0,onlyv?1:2,st,&vi,&ia,0,&vs,&ra,&ms,&ds,&bs,0,pl};VkPipeline p;double t=now();CK(vkCreateGraphicsPipelines(d,0,1,&gc,0,&p));t=now()-t;total+=t;if(r==0)printf("%8.1f ms %6ld words %s\n",t,n,strrchr(names[k],'/')+1);
 vkDestroyPipeline(d,p,0);vkDestroyShaderModule(d,m,0);vkDestroyPipelineLayout(d,pl,0);vkDestroyDescriptorSetLayout(d,dl,0);free(w);}
 printf("total %.0f ms for %d pipelines, %.1f ms each\n",total,count*rounds,total/(count*rounds));return 0;}
