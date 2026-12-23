#version 450
layout(std430,binding=0) readonly buffer V{ vec4 v[]; };
layout(std430,binding=1) readonly buffer C{ vec4 c[]; };
layout(push_constant) uniform P{ uint base; uint pad; };
layout(constant_id=0) const float K=1.0;
layout(location=0) out vec4 o;
void main(){ uint i=(gl_VertexIndex+base)&0xffffu; vec4 p=v[i];
 mat4 m=mat4(c[0],c[1],c[2],c[3]); mat4 n=mat4(c[4],c[5],c[6],c[7]);
 vec4 q=n*(m*vec4(p.xyz*K,1.0)); o=q+c[8]; gl_Position=vec4(q.xy*0.01+vec2(fract(p.x*7.0),fract(p.y*5.0))*0.02,0.5,1.0); }
