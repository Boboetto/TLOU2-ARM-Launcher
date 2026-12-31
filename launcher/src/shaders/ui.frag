#version 300 es
precision highp float;
in vec2 vUv; in vec4 vCol; in vec4 vPar;
out vec4 o;
uniform sampler2D uAtlas, uTitle;
uniform float uScale;
// Distance to a box with round corners; p from its middle, in pixels.
float box(vec2 p, vec2 half_, float r) { vec2 q = abs(p) - half_ + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
void main() {
    int m = int(vPar.x + 0.5);
    float a = 1.0;
    vec3 rgb = vCol.rgb;
    if (m == 1) a = texture(uAtlas, vUv).r;
    else if (m == 2) a = clamp(0.5 - box(vUv, vPar.yz, vPar.w), 0.0, 1.0);                          // plate
    else if (m == 3) a = clamp(0.5 + uScale * 0.75 - abs(box(vUv, vPar.yz, vPar.w) + uScale * 0.75), 0.0, 1.0);   // its edge
    else if (m == 4) {            // grain of dust, y: how much out of focus
        float d = length(vUv - 0.5) * 2.0;
        a = mix(exp(-d * d * 5.0), smoothstep(1.0, 0.75, d) * (0.45 + 0.55 * d), vPar.y) * smoothstep(1.0, 0.9, d);
    } else if (m == 5) {            // ring, y: thickness / radius, z: pixels
        float d = length(vUv - 0.5) * 2.0, w = 2.0 / vPar.z;
        a = smoothstep(1.0, 1.0 - w, d) * smoothstep(1.0 - vPar.y - w, 1.0 - vPar.y, d);
    } else if (m == 6) {            // soft light or shadow around a plate, w: its reach
        float d = max(box(vUv, vPar.yz, vPar.w * 0.5) / vPar.w, 0.0);
        a = pow(max(1.0 - d, 0.0), 2.5);
    } else if (m == 7) a = texture(uTitle, vUv).a;                 // the official title
    else if (m == 8) a = smoothstep(0.0, 0.25, vUv.x) * smoothstep(1.0, 0.75, vUv.x);   // line that fades at both ends
    a *= vCol.a;
    o = vec4(rgb * a, a * (1.0 - vPar.w * float(m == 4)));  // dust adds light
}
