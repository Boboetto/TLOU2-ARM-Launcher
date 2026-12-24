#version 460
layout(constant_id=0) const float K=1.0; layout(location=0) in vec4 a; layout(location=1) in vec4 b; layout(location=2) in vec4 c;
layout(std140,set=0,binding=0) uniform U{vec4 m[16];}; layout(std430,set=0,binding=4) readonly buffer S{vec4 s[];};
layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; layout(location=2) out vec4 o2; layout(location=3) out vec4 o3;
void main(){vec4 p=vec4(a.xyz,1); p=vec4(dot(p,m[0]),dot(p,m[1]),dot(p,m[2]),1)+s[gl_InstanceIndex]; for(int i=0;i<4;i++)p=p*K+m[4+i].wzyx; gl_Position=vec4(p.xyz*1e-3+vec3(a.xy,0.5),1); o0=b;o1=c*K;o2=p;o3=b.wzyx;}
