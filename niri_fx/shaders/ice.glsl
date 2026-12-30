// SPDX-License-Identifier: MIT
// Original freeze: feathered frost grows in from the edges, sets into blue ice, then thins to lace.
@MATERIAL@
@FAST_NOISE@
// One curved frost plume per cell: a spine with barbs, and finer barbs on those.
vec3 ice_plume(vec2 g, float bias) {
    vec2 cell = floor(g), best = vec2(0.0), seed = vec2(0.0);
    float near = 9.0, second = 9.0;
    for (int i = 0; i < 9; i++) {
        vec2 c = cell + vec2(mod(float(i), 3.0) - 1.0, floor(float(i) / 3.0) - 1.0), r = fx_rand2(c + bias);
        vec2 d = g - c - 0.5 - 0.7 * (r - 0.5);
        // Stretched distance makes long overlapping plumes instead of round cells.
        vec2 way = r - 0.5;
        float along = dot(d, way) * inversesqrt(dot(way, way) + 1e-5), l = dot(d, d) - along * along * 0.55;
        if (l < near) { second = near; near = l; best = d; seed = r; } else second = min(second, l);
    }
    vec2 way = normalize(seed - 0.4999);
    vec2 q = vec2(dot(way, best), way.x * best.y - way.y * best.x);
    q.y += q.x * q.x * (seed.y - 0.5) * 1.7;
    float off = abs(q.y), barb = q.x - off * (0.95 + 0.5 * seed.y) + off * off * 0.5;
    float d1 = abs(fract(barb * 9.0 + seed.y * 7.0) - 0.5) * 2.0;
    float d2 = abs(fract((off + d1 * 0.03) * 21.0) - 0.5) * 2.0;
    float fade = 1.0 - smoothstep(0.0, 0.62, off);
    float spine = exp(-off * 70.0), ribs = pow(1.0 - d1, 3.0) * fade, tiny = pow(1.0 - d2, 2.0) * pow(1.0 - d1, 1.0) * fade;
    return vec3(max(spine, max(ribs * 0.75, tiny * 0.5)), sqrt(near), smoothstep(0.0, 0.12, second - near));
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    if (fx_outside(px, size)) return fx_capture(px, size) * (1.0 - smoothstep(0.2, 0.55, p));
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    vec2 q = px / u, wide = fx_field2(q / 95.0) - 0.5, mid = fx_field2(q / 24.0 + 4.0) - 0.5;
    vec2 margin = min(px, size - px);
    float inset = min(margin.x, margin.y) / (0.5 * min(size.x, size.y));
    float order = inset * 0.62 + wide.x * 0.42 + mid.x * 0.08 + 0.12;
    float growth = p * 1.75 - order;
    // Clear glass ahead of the frost costs one lookup.
    if (growth < -0.16) return fx_capture(px, size);
    float cloud = 0.5 + wide.y * 0.9 + mid.y * 0.55, away = clamp((p - 0.5) / 0.45, 0.0, 1.0);
    float limit = away * 1.35 - 0.12, edge = (1.0 - inset) * 0.32 + mid.x * 0.3 + 0.08;
    // Skip ice that has already gone even where a plume would be thickest.
    if (limit - 0.09 > 0.5 + clamp(cloud * 0.5 + 0.05 + (1.0 - inset) * 0.22, 0.0, 1.0) * 0.35 + edge) return vec4(0.0);
    vec3 plume = ice_plume((q + wide * 60.0 + mid * 7.0) / 118.0, 0.0);
    float fern = plume.x * plume.z;
    float begin = smoothstep(0.0, 0.1, p);
    // Plumes reach ahead; milky frost fills in behind them.
    float lead = smoothstep(-0.15, 0.03, growth - (1.0 - fern) * 0.13) * begin, set = smoothstep(0.02, 0.34, growth) * begin;
    float powder = fx_field(q / 3.1 + 9.0);
    // Uneven ice bends the picture and pulls it toward blue.
    vec2 bend = (wide * 20.0 + mid * 15.0 + (fern - 0.3) * 3.5) * u * set;
    vec4 color = fx_capture(clamp(px + bend, vec2(0.5), max(size - 0.5, vec2(0.5))), size);
    float alpha = color.a, gray = dot(color.rgb, vec3(0.3, 0.59, 0.11));
    vec3 tint = fx_edge_color(), pale = mix(tint, vec3(1.0), 0.62);
    vec3 deep = mix(vec3(gray), color.rgb, 0.5) * mix(vec3(1.0), tint, 0.55) * 0.8 + tint * alpha * 0.1;
    color.rgb = mix(color.rgb, deep, set * 0.9);
    float milk = clamp(cloud * 0.5 + (powder - 0.5) * 0.3 + (1.0 - inset) * 0.22 - 0.1, 0.0, 1.0) * set;
    float white = clamp(milk * 0.62 + fern * lead * (0.72 - 0.3 * set), 0.0, 0.92);
    color.rgb = mix(color.rgb, pale * alpha, white * min(0.55 + 0.45 * power, 1.0));
    // A soft sheen crosses once the ice has set; relief comes from the slow noise slope.
    float sheen = dot(px / size, vec2(0.75, 0.35)) + wide.x * 0.35 - (p - 0.32) * 2.7;
    float gleam = exp(-sheen * sheen * 55.0) * set * (0.3 + 0.7 * fern + 0.3 * powder);
    float twinkle = step(0.965, fx_rand2(floor(q / 2.6)).x) * pow(0.5 + 0.5 * sin(p * 40.0 + powder * 30.0 + q.x * 0.3), 5.0);
    color.rgb = min(color.rgb + pale * (gleam * 0.5 + twinkle * set * 0.8) * power * alpha, vec3(alpha));
    // Clear ice goes first, from the middle outward. Plumes last a moment longer.
    float thick = fern * 0.5 + milk * 0.35 + edge;
    float keep = smoothstep(limit - 0.09, limit + 0.09, thick);
    float rim = keep * (1.0 - keep) * 4.0 * step(0.001, away);
    color.rgb = min(color.rgb + pale * rim * 0.35 * power * alpha, vec3(alpha));
    return color * keep * (1.0 - smoothstep(0.88, 1.0, p));
}
