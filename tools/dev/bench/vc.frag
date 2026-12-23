#version 460
layout(location=0) in vec4 o[OUTS];
layout(location=0) out vec4 c;
void main(){ vec4 s=vec4(0); for(int i=0;i<OUTS;i++) s+=o[i]; c=s; }
