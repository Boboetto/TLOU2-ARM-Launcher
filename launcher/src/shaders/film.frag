#version 300 es
// Last pass on the background: full resolution, film grain, vignette, black bars.
precision highp float;
in vec2 vUv;
out vec4 o;
uniform sampler2D uScene;
uniform vec2 uRes;
uniform float uT, uDim, uBars, uBlack;
float h(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {
    vec3 c = texture(uScene, vec2(vUv.x, 1.0 - vUv.y)).rgb;
    vec2 q = vUv - 0.5;
    c *= 1.0 - smoothstep(0.25, 0.95, length(q * vec2(1.15, 1.0))) * 0.75;
    c *= 1.0 - uDim;
    float tick = floor(uT * 24.0);
    vec2 px = floor(vUv * uRes / 1.5);
    float g = h(px + fract(tick * 0.317) * 811.0) + h(px + fract(tick * 0.173) * 577.0) - 1.0;
    float l = dot(c, vec3(0.33));
    c += g * (0.018 + 0.075 * sqrt(l) * (1.0 - l));
    c *= 1.0 - uBlack;
    c *= step(uBars, vUv.y) * step(uBars, 1.0 - vUv.y);
    o = vec4(c, 1.0);
}
