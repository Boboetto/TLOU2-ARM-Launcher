// join <in.spv> <out.spv> [items] [groups]: the emulator's JoinDispatches on a file
#include <cstdio>
#include <cstdlib>
#include "shader_recompiler/backend/spirv/join_dispatches.cpp"
int main(int c,char**v){std::vector<std::uint32_t> w;if(FILE*f=fopen(v[1],"rb")){std::uint32_t x;while(fread(&x,4,1,f)==1)w.push_back(x);fclose(f);}
 Shader::Backend::SPIRV::JoinLayout l{c>3?(std::uint32_t)atoi(v[3]):16,c>4?(std::uint32_t)atoi(v[4]):1024};std::string why;auto o=JoinDispatches(w,l,why);
 if(o.empty()){printf("%s: no: %s\n",v[1],why.c_str());return 1;}FILE*f=fopen(v[2],"wb");fwrite(o.data(),4,o.size(),f);fclose(f);printf("%s: table at %u, %zu -> %zu words\n",v[1],l.binding,w.size(),o.size());}
