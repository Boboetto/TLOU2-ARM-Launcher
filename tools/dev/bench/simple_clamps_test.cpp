// c.cpp: runs SimplifyClamps over shader files: c <out folder> <file.spv>...
#include <cstdio>
#include <fstream>
#include <vector>
#include <iterator>
#include <string>
#include "shader_recompiler/backend/spirv/simple_clamps.h"
int main(int n,char**a){int c=0;for(int i=2;i<n;i++){std::ifstream f(a[i],std::ios::binary);std::vector<char> b{std::istreambuf_iterator<char>(f),{}};std::vector<unsigned> w((unsigned*)b.data(),(unsigned*)(b.data()+b.size()));auto r=Shader::Backend::SPIRV::SimplifyClamps(w);if(r.empty())continue;c++;std::string s=a[i];std::ofstream o(std::string(a[1])+s.substr(s.rfind('/')),std::ios::binary);o.write((char*)r.data(),r.size()*4);}printf("%d changed\n",c);}
