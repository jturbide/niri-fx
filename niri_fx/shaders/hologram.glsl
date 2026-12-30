// SPDX-License-Identifier: MIT
// Original projected hologram: a scan plane, luminous wireframe and light cone.
@MATERIAL@
float holo_luma(vec4 c) { return dot(c.rgb, vec3(0.299, 0.587, 0.114)); }
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@, time = p * 9.0;
    if (px.x < -170.0 * u || px.x > size.x + 170.0 * u || px.y < -90.0 * u || px.y > size.y + 190.0 * u) return vec4(0.0);
    vec3 tint = fx_edge_color(), pale = mix(tint, vec3(1.0), 0.6);
    float ghost = smoothstep(0.0, 0.26, p), sweep = smoothstep(0.2, 0.9, p);
    float plane = mix(size.y + 24.0 * u, -24.0 * u, sweep), below = px.y - plane;
    float ending = 1.0 - smoothstep(0.88, 1.0, p), start = smoothstep(0.08, 0.24, p);
    ending *= ending;
    vec4 result = vec4(0.0);
    if (below < 1.0) {
        // A few narrow bands slip sideways; most of the image remains readable.
        float band = floor(px.y / (13.0 * u)), tick = floor(time * 3.0);
        float slip = step(0.86, fx_hash(vec2(band, tick))) * (fx_hash(vec2(tick, band)) - 0.5) * 34.0 * u * ghost;
        slip += sin(px.y / (19.0 * u) + time * 4.0) * 1.6 * u * ghost + exp(below / (16.0 * u)) * 12.0 * u * sin(px.y * 0.9) * start;
        vec2 s = px + vec2(slip, 0.0);
        vec4 color = fx_capture(s, size);
        float shift = 2.6 * u * ghost;
        vec4 left = fx_capture(s - vec2(shift + 0.01, 0.0), size), right = fx_capture(s + vec2(shift + 0.01, 0.0), size);
        vec4 above = fx_capture(s - vec2(0.0, 1.5 * u), size), under = fx_capture(s + vec2(0.0, 1.5 * u), size);
        float luma = holo_luma(color), wire = abs(holo_luma(left) - holo_luma(right)) + abs(holo_luma(above) - holo_luma(under)) + abs(left.a - right.a) + abs(above.a - under.a);
        float frame = min(min(s.x, size.x - s.x), min(s.y, size.y - s.y));
        wire = min(wire * 1.5, 1.0) + exp(-abs(frame - 1.0) / 1.4) * step(0.0, frame);
        float lines = 0.72 + 0.28 * sin(px.y * 6.2831853 / 4.0), roll = pow(0.5 + 0.5 * sin(px.y / (62.0 * u) - time * 2.2), 8.0);
        float flicker = 0.9 + 0.1 * sin(time * 31.0);
        vec3 image = tint * (0.07 + 0.66 * luma * (1.0 - 0.42 * luma) + 0.2 * roll) * color.a;
        image.r += tint.r * 0.25 * (left.r - luma);
        image += pale * wire * 0.62 * max(color.a, 0.4) * power;
        image *= lines * flicker;
        vec4 holo = vec4(image, color.a * 0.72);
        if (frame < 0.0) holo = color * (1.0 - ghost);
        float edge = clamp(-below, 0.0, 1.0);
        result = mix(color, holo, ghost) * edge;
    }
    // The original shadow fades by itself; the plane must not cut it.
    if (below > -1.0 && fx_outside(px, size)) result += fx_capture(px, size) * (1.0 - ghost) * clamp(below + 1.0, 0.0, 1.0);
    // Behind the plane, only streaks and points of light remain for a moment.
    float inside = smoothstep(-1.0, 1.0, min(px.x, size.x - px.x)), trail = max(below, 0.0) / u;
    float column = fx_hash(vec2(floor(px.x / (3.0 * u)), 4.0));
    float rays = pow(column, 3.0) * exp(-trail / (12.0 + 95.0 * column * column)) * step(0.0, below) * inside;
    vec2 q = vec2(px.x, px.y + sweep * 60.0 * u) / (8.0 * u), id = floor(q), dot_at = fract(q) - 0.5;
    float points = exp(-dot(dot_at, dot_at) * 34.0) * step(0.5, fx_hash(id)) * exp(-trail / (18.0 + 80.0 * fx_hash(id + 9.0))) * step(0.0, below) * inside * step(px.y, size.y + 4.0);
    float wide = exp(-max(max(-px.x, px.x - size.x), 0.0) / (38.0 * u));
    float beam = (exp(-abs(below) / (1.3 * u)) * 1.25 + exp(-abs(below) / (9.0 * u)) * 0.42 + exp(-abs(below) / (46.0 * u)) * 0.16) * wide;
    // The projector fan joins its source to the current scan plane.
    vec2 lamp = vec2(size.x * 0.5, size.y + 120.0 * u);
    float rise = clamp((lamp.y - px.y) / max(lamp.y - plane, 1.0), 0.0, 1.0);
    float across = (px.x - lamp.x) / max(size.x * 0.5 * rise, 1.0);
    float fan = step(px.y, lamp.y) * step(0.0, below) * (1.0 - smoothstep(0.86, 1.02, abs(across))) * (0.35 + 0.65 * fx_noise(vec2(across * 22.0, time * 1.5)));
    fan *= mix(0.42, 0.1, rise);
    vec2 bulb = (px - lamp) / u;
    float source = exp(-length(bulb * vec2(0.28, 1.0)) / 5.0) * 1.1 + exp(-length(bulb * vec2(0.5, 1.0)) / 20.0) * 0.3;
    float glow = (beam + rays * 0.75 + points * 0.9 + fan + source) * start * ending * power;
    vec3 light = tint * glow + vec3(1.0) * (exp(-abs(below) / (1.6 * u)) * wide * 0.7 + source * 0.3) * start * ending * power;
    // Covering as much as it emits keeps the beam colored over a bright desktop.
    return fx_light(result * ending, light, glow * 0.92);
}
