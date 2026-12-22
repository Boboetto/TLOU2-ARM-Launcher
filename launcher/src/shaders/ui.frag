#version 300 es
precision highp float;
in vec2 vUv; in vec4 vCol; in vec4 vPar; in vec2 vPx;
out vec4 o;
uniform sampler2D uAtlas, uFace;
uniform float uScale;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
// Print worn by time: chips gathered in patches, a few hair scratches, most of the letter intact.
float worn(vec2 p, float k) {
    float patch_ = smoothstep(0.42, 0.78, noise(p * vec2(0.016, 0.024) + 40.0));
    float chip = noise(p * 0.21) * 0.45 + noise(p * 0.55 + 9.0) * 0.35 + noise(p * 1.3 + 3.0) * 0.20;
    float hole = smoothstep(0.625, 0.685, chip + patch_ * 0.12 - (1.0 - patch_) * 0.10);
    vec2 q = vec2(p.x * 0.94 + p.y * 0.34, p.y * 0.94 - p.x * 0.34);
    float hair = smoothstep(0.80, 0.86, noise(vec2(q.x * 0.012, q.y * 0.42))) * smoothstep(0.35, 0.6, noise(q * 0.03 + 5.0));
    return 1.0 - k * max(hole, hair * 0.8);
}
void main() {
    int m = int(vPar.x + 0.5);
    vec2 p = vPx / uScale;
    float a = 1.0;
    vec3 rgb = vCol.rgb;
    if (m == 1) a = texture(uAtlas, vUv).r;
    else if (m == 2) a = texture(uAtlas, vUv).r * worn(p, vPar.y);
    else if (m == 3) {
        // Dry brush. y: seed, z: how much is painted, w: width / height
        float x = vUv.x, y = vUv.y, s = vPar.y;
        float mid = 0.5 + (noise(vec2(x * 2.5, s)) - 0.5) * 0.16;
        float half_h = 0.40 * (0.80 + 0.30 * noise(vec2(x * 7.0, s + 4.0))) * smoothstep(-0.02, 0.035, x);
        float edge = half_h - abs(y - mid) + (noise(vec2(x * vPar.w * 1.3, y * 30.0 + s)) - 0.5) * 0.13;
        float hair = noise(vec2(x * vPar.w * 0.22 + s, y * 34.0)) * 0.65 + noise(vec2(x * vPar.w * 1.1, y * 75.0 + s)) * 0.35;
        float front = vPar.z * 1.18 - 0.02;
        float dry = mix(0.05, 0.62, smoothstep(0.25, 1.0, x / max(vPar.z, 0.001)));
        a = smoothstep(0.0, 0.05, edge) * smoothstep(dry, dry + 0.16, hair + 0.10);
        a *= smoothstep(0.0, 0.03, front - x - 0.16 * noise(vec2(y * 26.0, s + 2.0)));
        // The bristles leave the wall one at a time.
        a *= smoothstep(0.0, 0.05, 0.985 - x - 0.30 * pow(noise(vec2(y * 34.0, s + 7.0)), 1.6) * smoothstep(0.55, 1.0, x));
        rgb *= 0.74 + 0.46 * hair;
    } else if (m == 4) {            // grain of dust, y: how much out of focus
        float d = length(vUv - 0.5) * 2.0;
        a = mix(exp(-d * d * 5.0), smoothstep(1.0, 0.75, d) * (0.45 + 0.55 * d), vPar.y) * smoothstep(1.0, 0.9, d);
    } else if (m == 5) {            // ring, y: thickness / radius, z: pixels
        float d = length(vUv - 0.5) * 2.0, w = 2.0 / vPar.z;
        a = smoothstep(1.0, 1.0 - w, d) * smoothstep(1.0 - vPar.y - w, 1.0 - vPar.y, d);
    } else if (m == 6) a = smoothstep(0.0, 1.0, 1.0 - vUv.x);   // hairline that fades to the right
    else if (m == 7) {              // title taken from the user's own picture
        vec3 t = texture(uFace, vUv).rgb;
        a = smoothstep(0.10, 0.80, dot(t, vec3(0.333)));
    }
    a *= vCol.a;
    o = vec4(rgb * a, a * (1.0 - vPar.w * float(m == 4)));  // dust adds light
}
