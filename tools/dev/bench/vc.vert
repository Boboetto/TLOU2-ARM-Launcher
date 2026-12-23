#version 460
layout(push_constant) uniform P { uint w; };
layout(location=0) out vec4 o[OUTS];
#ifdef READS
layout(set=0,binding=0) readonly buffer B { uint b[]; };
#endif
void main(){ uint v=gl_VertexIndex; float x=float(v%w)/float(w)*1.9-0.95, y=float(v/w)/float(w)*1.9-0.95; uint k=0u;
#ifdef READS
 for(int i=0;i<READS;i++) k+=b[(v*4u+uint(i)*4096u)&0x3ffffu];
#endif
 gl_Position=vec4(x,y,float(k&1u)*0.001,1.0); for(int i=0;i<OUTS;i++) o[i]=vec4(x,y,float(i),float(k)); }
