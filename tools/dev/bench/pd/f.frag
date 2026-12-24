#version 460
layout(constant_id=0) const float K=1.0; layout(location=0) in vec4 i0; layout(location=1) in vec4 i1; layout(location=2) in vec4 i2; layout(location=3) in vec4 i3;
layout(std140,set=0,binding=1) uniform U{vec4 m[16];}; layout(set=0,binding=8) uniform texture2D T[8]; layout(set=0,binding=16) uniform sampler Q[4]; layout(std430,set=0,binding=5) readonly buffer S{vec4 s[];};
layout(location=0) out vec4 c0; layout(location=1) out vec4 c1;
void main(){vec4 t=vec4(0); 
 t+=texture(sampler2D(T[0],Q[0]),i0.xy)+texture(sampler2D(T[1],Q[1]),i0.zw)+texture(sampler2D(T[2],Q[2]),i1.xy)+texture(sampler2D(T[3],Q[3]),i1.zw)+texture(sampler2D(T[4],Q[0]),i2.xy)+texture(sampler2D(T[5],Q[1]),i2.zw)+texture(sampler2D(T[6],Q[2]),i3.xy)+texture(sampler2D(T[7],Q[3]),i3.zw);
 c0=t*m[0]*K+s[0]; c1=t.wzyx*m[1];}
