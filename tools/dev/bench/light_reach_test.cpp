// r <out folder> <file.spv>...: puts the test of a light's reach first (light_reach.cpp)
#include <cstdio>
#include <fstream>
#include <iterator>
#include "shader_recompiler/backend/spirv/light_reach.h"
int main(int n, char** a) {
    int done = 0, left = 0;
    for (int i = 2; i < n; ++i) {
        std::ifstream f{a[i], std::ios::binary}; std::vector<char> b{std::istreambuf_iterator<char>{f}, {}};
        std::string why; std::string name = a[i]; name = name.substr(name.rfind('/') + 1);
        const auto r = Shader::Backend::SPIRV::TestLightReachFirst({reinterpret_cast<uint32_t*>(b.data()), b.size() / 4}, &why);
        if (!r.empty()) { ++done; std::ofstream o{std::string{a[1]} + "/" + name, std::ios::binary}; o.write((char*)r.data(), r.size() * 4); }
        if (!why.empty()) { ++left; printf("%s: %s%s\n", name.c_str(), why.c_str(), r.empty() ? "" : " (partly done)"); }
    }
    printf("%d changed, %d with a remark, of %d\n", done, left, n - 2);
}
