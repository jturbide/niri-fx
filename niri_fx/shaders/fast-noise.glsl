// SPDX-License-Identifier: MIT
// Sine-free lattice noise: all four corners share one vector hash.
vec2 fx_rand2(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973) + niri_random_seed * vec3(0.71, 0.37, 0.53));
    q += dot(q, q.yzx + 33.33);
    return fract((q.xx + q.yz) * q.zy);
}
vec2 fx_field2(vec2 p) {
    vec2 i = floor(p), f = p - i;
    f *= f * (3.0 - 2.0 * f);
    vec4 a = fract((i.x + vec4(0.0, 1.0, 0.0, 1.0)) * 0.1031 + niri_random_seed * 0.71);
    vec4 b = fract((i.y + vec4(0.0, 0.0, 1.0, 1.0)) * 0.1030 + niri_random_seed * 0.37);
    vec4 d = a * (b + 33.33) + b * (a + 33.33) + a * (a + 33.33);
    a += d;
    b += d;
    vec4 m = fract((a + b) * a), n = fract((a + b) * b);
    vec4 w = vec4((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y);
    return vec2(dot(m, w), dot(n, w));
}
float fx_field(vec2 p) { return fx_field2(p).x; }
