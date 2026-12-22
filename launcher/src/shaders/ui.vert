#version 300 es
layout(location = 0) in vec2 aPos;
layout(location = 1) in vec2 aUv;
layout(location = 2) in vec4 aCol;
layout(location = 3) in vec4 aPar;
uniform vec2 uRes;
out vec2 vUv; out vec4 vCol; out vec4 vPar; out vec2 vPx;
void main() {
    vUv = aUv; vCol = aCol; vPar = aPar; vPx = aPos;
    gl_Position = vec4(aPos / uRes * vec2(2.0, -2.0) + vec2(-1.0, 1.0), 0.0, 1.0);
}
