#version 450
layout(std430,binding=2) readonly buffer D{ vec4 d[]; };
layout(location=0) in vec4 i; layout(location=0) out vec4 o0; layout(location=1) out vec4 o1;
void main(){ o0=i*d[0]+d[1]; o1=i.wzyx*d[2]+d[3]; }
