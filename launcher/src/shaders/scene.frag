#version 300 es
// Living background. Two scenes: the two faces (home) and the flooded city (everything else).
// With the official pictures they are brought to life, without them both are drawn here.
precision highp float;
in vec2 vUv;
out vec4 o;
uniform sampler2D uLeft, uRight, uCity;
uniform vec2 uHas;      // pictures present: the two faces, city
uniform float uT;       // seconds
uniform float uAspect;
uniform float uMix;     // 0 faces, 1 city
uniform float uReveal;  // 0 black, 1 visible
uniform float uPush;    // the game starts: the two sides part
uniform float uDawn;    // the city comes out of the fog
uniform vec2 uCam;      // stick, -1..1

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
    float a = 0.5, s = 0.0; mat2 m = mat2(1.6, 1.2, -1.2, 1.6);
    for (int i = 0; i < 4; i++) { s += a * noise(p); p = m * p + 7.3; a *= 0.5; }
    return s;
}
const vec2 PAGE = vec2(0.5467, 0.9524);   // part of a picture (3840x1240) that fills a 16:9 screen
const vec2 FACE_L = vec2(0.33, 0.36), FACE_R = vec2(0.68, 0.33);

vec3 side(sampler2D t, vec2 uv, float corner, vec2 face, float dir) {
    float zoom = 1.030 + 0.010 * sin(uT * 0.19 + dir) + 0.16 * uPush;
    vec2 p = face + (uv - face) / zoom;
    // The figure is closer than the city behind: it moves more with the camera.
    vec2 q = (p - face - vec2(0.0, 0.10)) * vec2(2.4, 1.5);
    float near = exp(-dot(q, q) * 2.2);
    p -= (vec2(sin(uT * 0.13), 0.5 * cos(uT * 0.17)) * 0.5 + uCam) * (near - 0.3) * 0.0060;
    p.x += dir * 0.13 * uPush;
    return texture(t, vec2(corner, 0.01235) + clamp(p, 0.0, 1.0) * PAGE).rgb;
}

vec3 faces(vec2 uv) {
    // Fill screens of any shape without stretching.
    float shape = uAspect / (16.0 / 9.0);
    uv = 0.5 + (uv - 0.5) * (shape < 1.0 ? vec2(shape, 1.0) : vec2(1.0, 1.0 / shape));
    // The two worlds meet in slow smoke.
    float smoke = fbm(vec2(uv.x * 5.0 - uT * 0.020, uv.y * 3.4 + uT * 0.035) + fbm(uv * 4.0 - uT * 0.015));
    float cut = smoothstep(0.40, 0.60, uv.x + (smoke - 0.47) * 0.20);
    vec3 a = side(uLeft, uv, 0.3787, FACE_L, 1.0), b = side(uRight, uv, 0.1139, FACE_R, -1.0);
    a *= 0.97 + 0.03 * sin(uT * 0.7);
    vec3 c = mix(a, b, cut);
    // A little haze on the seam, and darkness below for the words.
    float seam = exp(-pow((uv.x - 0.5) * 7.0, 2.0));
    c = mix(c, vec3(0.40, 0.38, 0.36) * (0.5 + smoke), seam * 0.18 * smoothstep(0.35, 0.8, smoke));
    vec2 w = (uv - vec2(0.5, 0.86)) * vec2(2.05, 1.65);
    c *= 1.0 - 0.80 * exp(-dot(w, w) * 2.2);
    c *= 1.0 - 0.55 * smoothstep(0.70, 1.05, uv.y);
    return c * (1.0 - 0.6 * uPush * seam);
}

vec3 city(vec2 uv) {
    float shape = uAspect / (16.0 / 9.0), zoom = 1.07 - 0.04 * uDawn;
    vec2 p = 0.5 + (uv - 0.5) * (shape < 1.0 ? vec2(shape, 1.0) : vec2(1.0, 1.0 / shape)) / zoom;
    p += (uCam + vec2(sin(uT * 0.07), 0.0)) * vec2(0.007, 0.003);
    // Clouds flow: two copies out of phase, each one fades before it stretches too much.
    float sky = (1.0 - smoothstep(0.15, 0.32, p.y)) * smoothstep(0.10, 0.30, p.x + 0.4 * (0.25 - p.y)) * (1.0 - smoothstep(0.60, 0.70, p.x));
    vec2 v = vec2(0.030, 0.004) * (0.6 + 0.8 * noise(p * 6.0)) * sky;
    float ph0 = fract(uT * 0.040), ph1 = fract(uT * 0.040 + 0.5);
    // Water: ripples grow towards the viewer; the fallen train and the bank stay still.
    float water = smoothstep(0.66, 0.74, p.y) * (1.0 - (1.0 - smoothstep(0.46, 0.50, p.x)) * (1.0 - smoothstep(0.76, 0.82, p.y)))
                * (1.0 - smoothstep(0.62, 0.68, p.x) * (1.0 - smoothstep(0.72, 0.79, p.y)));
    float near = clamp((p.y - 0.62) * 2.6, 0.0, 1.0);
    vec2 w = vec2(p.x * mix(80.0, 28.0, near), p.y * mix(300.0, 90.0, near) - uT * 1.1);
    vec2 rip = (vec2(noise(w), noise(w + 31.7)) - 0.5) * vec2(0.010, 0.006) * (0.3 + near) * water;
    vec3 a = texture(uCity, clamp(p + rip - v * (ph0 - 0.5), 0.002, 0.998)).rgb;
    vec3 b = texture(uCity, clamp(p + rip - v * (ph1 - 0.5), 0.002, 0.998)).rgb;
    vec3 c = mix(a, b, abs(ph0 * 2.0 - 1.0));
    c += water * pow(noise(w * 1.7 + 5.0), 7.0) * exp(-abs(p.x - 0.52) * 7.0) * vec3(0.20, 0.25, 0.30);
    return c;
}

// --- drawn scene, used when a picture is missing ---
// Height of the ruined buildings at x, a shade for the face of the building, and where its middle is.
vec3 ruins(float x, float seed, float dens) {
    float i = floor(x * dens), f = fract(x * dens), h = hash(vec2(i, seed));
    float w = 0.70 + 0.30 * hash(vec2(i, seed + 3.0));
    float low = 0.10 + 0.06 * noise(vec2(x * dens * 3.0, seed));   // rubble and trees between them
    if (f > w || h < 0.12) return vec3(low, 0.0, x);
    float kind = hash(vec2(i, seed + 5.0)), u = f / w, top = 0.22 + 0.78 * h * h;
    if (kind > 0.62) top *= 0.80 + 0.20 * floor(noise(vec2(floor(u * 7.0), seed + i)) * 4.0) / 4.0 - 0.22 * u;   // collapsed
    else if (kind > 0.40) top *= u > 0.35 ? 1.0 : 0.80;                                                           // stepped
    else if (abs(u - 0.5) < 0.025) top *= 1.16;                                                                    // antenna
    return vec3(max(top, low), 0.35 + 0.65 * hash(vec2(i, seed + 8.0)), (i + 0.5 * w) / dens);
}
vec3 drawn(vec2 uv, float home) {
    vec2 p = vec2((uv.x - 0.5) * uAspect, uv.y);
    float horizon = 0.62, glint = 0.0, d = p.y - horizon;
    vec2 moon = vec2(mix(0.52, 0.40, home), 0.235);
    vec2 s = p;
    if (d > 0.0) {
        float z = 1.0 / (d + 0.035);
        vec2 q = vec2(p.x * z * 2.6, z * 7.0 + uT * 0.55);
        float a = noise(q + vec2(uT * 0.10, 0.0)), b = noise(q * vec2(2.3, 2.7) - vec2(uT * 0.22, -uT * 0.3));
        float wave = a * 0.6 + b * 0.4;
        glint = smoothstep(0.60, 0.78, wave);
        s = vec2(p.x + (wave - 0.5) * 0.10 * (0.15 + d), horizon - d * 1.05 - (wave - 0.5) * 0.10 * (0.1 + d));
    }
    float md = length(s - moon);
    vec2 cp = vec2(s.x * 1.5 + uT * 0.010, s.y * 5.0);
    float cl = fbm(cp + 1.4 * fbm(cp * 0.7 - uT * 0.012));
    float body = smoothstep(0.30, 0.74, cl);
    float glow = exp(-md * 3.4);
    vec3 c = mix(vec3(0.030, 0.044, 0.060), vec3(0.200, 0.250, 0.285), pow(clamp(s.y / horizon, 0.0, 1.0), 1.6));
    c = mix(c, c * 0.40 + vec3(0.30, 0.35, 0.38) * glow * glow, body);
    c += vec3(0.30, 0.355, 0.39) * glow * (0.35 + 0.65 * (1.0 - body)) * 0.75;
    // The light catches the edge of the clouds.
    c += vec3(0.62, 0.68, 0.70) * exp(-md * 7.0) * smoothstep(0.30, 0.45, cl) * smoothstep(0.62, 0.45, cl) * 0.8;
    c += vec3(0.95, 0.94, 0.88) * smoothstep(0.036, 0.031, md) * (1.0 - 0.92 * body) * (0.82 + 0.18 * noise(s * 70.0));
    for (int i = 0; i < 4; i++) {
        float k = float(i);
        float at = 20.0 + k * 3.71 + uCam.x * 0.008 * (k + 1.0);
        vec3 r = ruins(s.x + at, 11.0 + k * 7.0, 13.0 - k * 2.6);
        float h = r.x * (0.13 + 0.095 * k) * (0.45 + 0.75 * smoothstep(0.02, 0.62, abs(r.z - at - moon.x + 0.05)));
        float in_ = smoothstep(horizon - h - 0.0015, horizon - h + 0.0015, s.y);
        vec3 wall = mix(vec3(0.150, 0.186, 0.212), vec3(0.016, 0.022, 0.028), pow(k / 3.0, 0.75));
        // Dead windows, and mist that rises from the water.
        vec2 g = vec2(s.x * (150.0 - k * 26.0), s.y * (120.0 - k * 20.0));
        float win = step(0.35, fract(g.x)) * step(0.40, fract(g.y)) * step(0.25, hash(floor(g) + k));
        wall *= (0.80 + 0.35 * r.y) * (1.0 - 0.30 * win * step(0.01, r.y));
        wall = mix(wall, vec3(0.185, 0.225, 0.250), smoothstep(horizon - 0.16, horizon, s.y) * (0.75 - 0.17 * k));
        c = mix(c, wall, in_);
    }
    if (d > 0.0) {
        c *= mix(0.80, 0.42, clamp(d * 2.6, 0.0, 1.0));
        float path = exp(-abs(p.x - moon.x) * (7.0 - d * 9.0));
        c += vec3(0.62, 0.68, 0.68) * glint * (path * 0.95 + 0.035);
    }
    return c;
}

float rain(vec2 uv, float t) {
    float r = 0.0;
    for (int i = 0; i < 3; i++) {
        float k = float(i), z = 1.0 + k * 0.8;
        vec2 p = vec2(uv.x * uAspect + uv.y * 0.10, uv.y) * vec2(46.0, 2.4) * z;
        float col = floor(p.x), sp = 2.6 + 1.8 * hash(vec2(col, k));
        p.y -= t * sp * z * 0.8 + hash(vec2(col, k + 9.0)) * 10.0;
        float cell = hash(vec2(col, floor(p.y) + k * 17.0));
        float fx = abs(fract(p.x) - 0.5), fy = fract(p.y);
        r += step(0.72, cell) * smoothstep(0.16, 0.0, fx) * smoothstep(0.0, 0.8, fy) * smoothstep(1.0, 0.9, fy) / z;
    }
    return r;
}

void main() {
    vec2 uv = vUv;
    vec3 a = vec3(0.0), b = vec3(0.0);
    float ink = fbm(uv * vec2(uAspect, 1.0) * 2.6 + 3.0);
    if (uMix < 0.999) {
        a = uHas.x > 0.5 ? faces(uv) : drawn(0.5 + (uv - 0.5) / (1.03 + 0.5 * uPush), 1.0) * (1.0 - 0.4 * smoothstep(0.45, 1.0, uv.y));
    }
    if (uMix > 0.001) {
        b = uHas.y > 0.5 ? city(uv) : drawn(uv, 0.0);
        // Lightning, rare: a double flash that lights the clouds from inside.
        float slot = floor(uT / 17.0), lt = uT - slot * 17.0 - 3.0 - 9.0 * hash(vec2(slot, 4.0));
        float flash = lt > 0.0 ? exp(-lt * 9.0) + 0.7 * step(0.16, lt) * exp(-(lt - 0.16) * 6.0) : 0.0;
        flash *= smoothstep(0.55, 0.0, uv.y) * smoothstep(0.35, 0.75, fbm(uv * 3.0 + slot));
        float f = fbm(vec2(uv.x * 1.8 + uT * 0.03, uv.y * 3.4) + fbm(uv * 2.4 - uT * 0.015));
        vec3 mist = mix(vec3(0.080, 0.100, 0.118), vec3(0.34, 0.35, 0.34), uDawn);
        b *= mix(0.70, 1.15, uDawn);
        b = mix(b, mist, clamp((1.0 - uDawn * 0.80) * smoothstep(0.25, 0.85, f) * 0.55, 0.0, 1.0));
        b *= mix(vec3(0.94, 0.99, 1.04), vec3(1.14, 1.02, 0.88), uDawn);
        b += vec3(0.50, 0.58, 0.68) * flash * 0.45;
        b += vec3(0.32, 0.38, 0.43) * rain(uv, uT) * mix(0.20, 0.06, uDawn);
    }
    vec3 c = mix(a, b, smoothstep(0.0, 1.0, uMix));
    // Out of the dark, from the middle to the sides.
    float th = abs(uv.x - 0.5) * 1.1 + (ink - 0.45) * 0.5;
    c *= smoothstep(th, th + 0.45, uReveal * 1.75 - 0.18);
    o = vec4(c, 1.0);
}
