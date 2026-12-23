// shstat [-a] file.spv...: what Turnip makes of each shader (compute or fragment); -a prints the code
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CK(x) do { VkResult r_ = (x); if (r_) { fprintf(stderr, "%s: %d\n", #x, r_); return 1; } } while (0)
#define F(name) PFN_##name name##_ = (PFN_##name)vkGetDeviceProcAddr(dev, #name)
typedef struct { unsigned op, w[8]; unsigned set, bind; int block; } Id;
int main(int argc, char** argv) {
  int asmout = 0; VkInstance inst;
  VkApplicationInfo ai = {VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_4};
  VkInstanceCreateInfo ici = {VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &ai};
  CK(vkCreateInstance(&ici, 0, &inst));
  unsigned n = 1; VkPhysicalDevice pd; vkEnumeratePhysicalDevices(inst, &n, &pd);
  VkPhysicalDevicePipelineExecutablePropertiesFeaturesKHR pe = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PIPELINE_EXECUTABLE_PROPERTIES_FEATURES_KHR, 0, 1};
  VkPhysicalDeviceGraphicsPipelineLibraryFeaturesEXT gl = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_GRAPHICS_PIPELINE_LIBRARY_FEATURES_EXT, &pe, 1};
  VkPhysicalDeviceRobustness2FeaturesEXT rb = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ROBUSTNESS_2_FEATURES_EXT, &gl};
  VkPhysicalDeviceWorkgroupMemoryExplicitLayoutFeaturesKHR wg = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_WORKGROUP_MEMORY_EXPLICIT_LAYOUT_FEATURES_KHR, &rb};
  VkPhysicalDeviceFragmentShaderBarycentricFeaturesKHR ba = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FRAGMENT_SHADER_BARYCENTRIC_FEATURES_KHR, &wg};
  VkPhysicalDeviceVulkan13Features v13 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES, &ba};
  VkPhysicalDeviceVulkan12Features v12 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, &v13};
  VkPhysicalDeviceVulkan11Features v11 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES, &v12};
  VkPhysicalDeviceFeatures2 f2 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, &v11};
  vkGetPhysicalDeviceFeatures2(pd, &f2);
  float prio = 1; VkDeviceQueueCreateInfo q = {VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, .queueCount = 1, .pQueuePriorities = &prio};
  const char* ext[] = {"VK_KHR_pipeline_executable_properties", "VK_KHR_pipeline_library", "VK_EXT_graphics_pipeline_library", "VK_EXT_robustness2", "VK_KHR_push_descriptor", "VK_KHR_workgroup_memory_explicit_layout", "VK_KHR_fragment_shader_barycentric"};
  unsigned nx = 0; vkEnumerateDeviceExtensionProperties(pd, 0, &nx, 0); VkExtensionProperties* xp = calloc(nx, sizeof *xp); vkEnumerateDeviceExtensionProperties(pd, 0, &nx, xp);
  unsigned have = 0; for (unsigned i = 0; i < 7; ++i) { int ok = 0; for (unsigned k = 0; k < nx; ++k) ok |= !strcmp(ext[i], xp[k].extensionName); if (ok) ext[have++] = ext[i]; else fprintf(stderr, "no %s\n", ext[i]); }
  VkPhysicalDeviceProperties pp; vkGetPhysicalDeviceProperties(pd, &pp); fprintf(stderr, "%s\n", pp.deviceName);
  VkDeviceCreateInfo dci = {VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, &f2, .queueCreateInfoCount = 1, .pQueueCreateInfos = &q, .enabledExtensionCount = have, .ppEnabledExtensionNames = ext};
  VkDevice dev; CK(vkCreateDevice(pd, &dci, 0, &dev));
  F(vkGetPipelineExecutablePropertiesKHR); F(vkGetPipelineExecutableStatisticsKHR); F(vkGetPipelineExecutableInternalRepresentationsKHR);
  int head = 0;
  for (int a = 1; a < argc; ++a) {
    if (!strcmp(argv[a], "-a")) { asmout = 1; continue; }
    FILE* f = fopen(argv[a], "rb"); if (!f) continue;
    fseek(f, 0, SEEK_END); long size = ftell(f); rewind(f);
    unsigned* c = malloc(size); fread(c, 1, size, f); fclose(f);
    if (size < 20 || c[0] != 0x07230203) { free(c); continue; }
    unsigned bound = c[3]; Id* ids = calloc(bound, sizeof(Id)); unsigned model = ~0u; char entry[64] = "main";
    for (unsigned i = 0; i < bound; ++i) ids[i].set = ids[i].bind = ~0u;
    VkDescriptorSetLayoutBinding b[512]; unsigned nb = 0;
    for (long i = 5; i < size / 4;) {
      unsigned op = c[i] & 0xffff, len = c[i] >> 16; unsigned* w = c + i + 1;
      if (!len) break;
      if (op == 15) { model = w[0]; snprintf(entry, 64, "%s", (char*)(w + 2)); }
      else if (op == 71) { if (w[1] == 33) ids[w[0]].bind = w[2]; if (w[1] == 34) ids[w[0]].set = w[2]; if (w[1] == 2) ids[w[0]].block = 1; }
      else if (op >= 19 && op <= 39) { Id* d = &ids[w[0]]; d->op = op; for (unsigned k = 1; k < len - 1 && k < 9; ++k) d->w[k - 1] = w[k]; }
      else if (op == 43) { ids[w[1]].op = 43; ids[w[1]].w[0] = w[2]; }
      else if (op == 59 && ids[w[1]].bind != ~0u) {
        unsigned t = ids[w[0]].w[1], cnt = 1, sc = w[2]; // the type pointed at
        while (ids[t].op == 28 || ids[t].op == 29) { cnt *= ids[t].op == 28 ? ids[ids[t].w[1]].w[0] : 1; t = ids[t].w[0]; }
        VkDescriptorType ty = sc == 12 ? VK_DESCRIPTOR_TYPE_STORAGE_BUFFER : ids[t].op == 30 ? VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER
          : ids[t].op == 26 ? VK_DESCRIPTOR_TYPE_SAMPLER : ids[t].op == 25 && ids[t].w[5] == 2 ? VK_DESCRIPTOR_TYPE_STORAGE_IMAGE
          : ids[t].op == 25 ? VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE : VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;
        unsigned k = 0; while (k < nb && b[k].binding != ids[w[1]].bind) ++k;
        if (k == nb && nb < 512) b[nb++] = (VkDescriptorSetLayoutBinding){ids[w[1]].bind, ty, cnt, VK_SHADER_STAGE_ALL, 0};
      }
      i += len;
    }
    VkDescriptorSetLayoutCreateInfo dl = {VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO, .flags = nb && nb < 32 ? VK_DESCRIPTOR_SET_LAYOUT_CREATE_PUSH_DESCRIPTOR_BIT_KHR : 0, .bindingCount = nb, .pBindings = b};
    VkDescriptorSetLayout sl; CK(vkCreateDescriptorSetLayout(dev, &dl, 0, &sl));
    VkPushConstantRange pr = {VK_SHADER_STAGE_ALL, 0, 64};
    VkPipelineLayoutCreateInfo pl = {VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO, .setLayoutCount = 1, .pSetLayouts = &sl, .pushConstantRangeCount = 1, .pPushConstantRanges = &pr};
    VkPipelineLayout lay; CK(vkCreatePipelineLayout(dev, &pl, 0, &lay));
    VkShaderModuleCreateInfo mi = {VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO, .codeSize = size, .pCode = c};
    VkPipelineShaderStageCreateInfo st = {VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, &mi, 0, model == 5 ? VK_SHADER_STAGE_COMPUTE_BIT : model == 0 ? VK_SHADER_STAGE_VERTEX_BIT : VK_SHADER_STAGE_FRAGMENT_BIT, .pName = entry};
    VkPipelineCreateFlags fl = VK_PIPELINE_CREATE_CAPTURE_STATISTICS_BIT_KHR | (asmout ? VK_PIPELINE_CREATE_CAPTURE_INTERNAL_REPRESENTATIONS_BIT_KHR : 0);
    VkPipeline p = 0; VkResult r = 1;
    if (model == 5) {
      VkComputePipelineCreateInfo ci = {VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO, .flags = fl, .stage = st, .layout = lay};
      r = vkCreateComputePipelines(dev, 0, 1, &ci, 0, &p);
    } else if (model == 4) {
      VkGraphicsPipelineLibraryCreateInfoEXT li = {VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_LIBRARY_CREATE_INFO_EXT, .flags = VK_GRAPHICS_PIPELINE_LIBRARY_FRAGMENT_SHADER_BIT_EXT};
      VkPipelineRenderingCreateInfo ri = {VK_STRUCTURE_TYPE_PIPELINE_RENDERING_CREATE_INFO, &li};
      VkPipelineMultisampleStateCreateInfo ms = {VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO, .rasterizationSamples = 1};
      VkPipelineDepthStencilStateCreateInfo ds = {VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO, .depthTestEnable = 1, .depthCompareOp = VK_COMPARE_OP_LESS_OR_EQUAL};
      VkGraphicsPipelineCreateInfo ci = {VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO, &ri, .flags = fl | VK_PIPELINE_CREATE_LIBRARY_BIT_KHR, .stageCount = 1, .pStages = &st, .pMultisampleState = &ms, .pDepthStencilState = &ds, .layout = lay};
      r = vkCreateGraphicsPipelines(dev, 0, 1, &ci, 0, &p);
    } else if (model == 0) {
      VkGraphicsPipelineLibraryCreateInfoEXT li = {VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_LIBRARY_CREATE_INFO_EXT, .flags = VK_GRAPHICS_PIPELINE_LIBRARY_PRE_RASTERIZATION_SHADERS_BIT_EXT};
      VkPipelineRenderingCreateInfo ri = {VK_STRUCTURE_TYPE_PIPELINE_RENDERING_CREATE_INFO, &li};
      VkPipelineViewportStateCreateInfo vs = {VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO, .viewportCount = 1, .scissorCount = 1};
      VkDynamicState dy[2] = {VK_DYNAMIC_STATE_VIEWPORT, VK_DYNAMIC_STATE_SCISSOR};
      VkPipelineDynamicStateCreateInfo dn = {VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO, .dynamicStateCount = 2, .pDynamicStates = dy};
      VkPipelineRasterizationStateCreateInfo rs = {VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO, .lineWidth = 1};
      VkGraphicsPipelineCreateInfo ci = {VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO, &ri, .flags = fl | VK_PIPELINE_CREATE_LIBRARY_BIT_KHR, .stageCount = 1, .pStages = &st, .pViewportState = &vs, .pRasterizationState = &rs, .pDynamicState = &dn, .layout = lay};
      r = vkCreateGraphicsPipelines(dev, 0, 1, &ci, 0, &p);
    }
    char* base = strrchr(argv[a], '/'); base = base ? base + 1 : argv[a];
    if (!r) {
      VkPipelineInfoKHR pi = {VK_STRUCTURE_TYPE_PIPELINE_INFO_KHR, 0, p}; unsigned ne = 0;
      vkGetPipelineExecutablePropertiesKHR_(dev, &pi, &ne, 0);
      for (unsigned e = 0; e < ne; ++e) {
        VkPipelineExecutableInfoKHR ei = {VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_INFO_KHR, 0, p, e}; unsigned ns = 0;
        vkGetPipelineExecutableStatisticsKHR_(dev, &ei, &ns, 0);
        VkPipelineExecutableStatisticKHR* s = calloc(ns, sizeof *s);
        for (unsigned k = 0; k < ns; ++k) s[k].sType = VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_STATISTIC_KHR;
        vkGetPipelineExecutableStatisticsKHR_(dev, &ei, &ns, s);
        if (!head) { printf("file"); for (unsigned k = 0; k < ns; ++k) printf("\t%s", s[k].name); puts(""); head = 1; }
        printf("%s", base); for (unsigned k = 0; k < ns; ++k) printf("\t%llu", (unsigned long long)s[k].value.u64); puts("");
        if (asmout) {
          unsigned nr = 0; vkGetPipelineExecutableInternalRepresentationsKHR_(dev, &ei, &nr, 0);
          VkPipelineExecutableInternalRepresentationKHR* x = calloc(nr, sizeof *x);
          for (unsigned k = 0; k < nr; ++k) x[k].sType = VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_INTERNAL_REPRESENTATION_KHR;
          vkGetPipelineExecutableInternalRepresentationsKHR_(dev, &ei, &nr, x);
          for (unsigned k = 0; k < nr; ++k) x[k].pData = malloc(x[k].dataSize + 1);
          vkGetPipelineExecutableInternalRepresentationsKHR_(dev, &ei, &nr, x);
          for (unsigned k = 0; k < nr; ++k) printf("=== %s\n%.*s\n", x[k].name, (int)x[k].dataSize, (char*)x[k].pData);
        }
        free(s);
      }
      vkDestroyPipeline(dev, p, 0);
    } else fprintf(stderr, "%s: model %u failed %d\n", base, model, r);
    vkDestroyPipelineLayout(dev, lay, 0); vkDestroyDescriptorSetLayout(dev, sl, 0); free(ids); free(c); fflush(stdout);
  }
  return 0;
}
