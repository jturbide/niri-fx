// SPDX-License-Identifier: MIT
// Original burning edge: scorch, char, embers, rising flames and sparks.
@MATERIAL@
vec3 burn_fire(float t) {
    vec3 base = fx_edge_color();
    t = clamp(t, 0.0, 1.5);
    return base * mix(base * base, vec3(1.0), smoothstep(0.1, 0.9, t)) * min(t * 1.7, 1.15)
        + vec3(1.0, 0.92, 0.7) * pow(max(t - 0.35, 0.0), 2.0) * 0.9;
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    if (px.x < -110.0 * u || px.x > size.x + 110.0 * u || px.y < -330.0 * u || px.y > size.y + 90.0 * u) return vec4(0.0);
    float angle = radians(@MATERIAL_ANGLE@), time = p * 6.0;
    vec2 dir = vec2(sin(angle), -cos(angle));
    float span = abs(dir.x) * size.x + abs(dir.y) * size.y;
    float along = dot(px - size * 0.5, dir) + span * 0.5;
    float ragged = (fx_noise(px / (115.0 * u) + 3.0) - 0.5) * 112.0 + (fx_noise(px / (33.0 * u) + 9.0) - 0.5) * 42.0
        + (fx_noise(px / (10.0 * u)) - 0.5) * 11.0;
    float reach = 84.0 * u, burn = p / 0.94;
    float front = mix(-reach, span + reach, burn * mix(1.0, burn, 0.25));
    float d = (along + ragged * u - front) / u;
    float heat = smoothstep(0.0, 0.1, p), fuel = 1.0 - smoothstep(span - 20.0 * u, span + reach, front);
    float grain = fx_noise(px / (4.5 * u) + vec2(0.0, time * 0.7));
    // The surface: heat haze, brown scorch, black char with live embers, hot rim.
    float near = exp(-max(d, 0.0) / 30.0) * heat;
    vec2 haze = vec2(fx_noise(px / (16.0 * u) + vec2(0.0, time * 2.0)) - 0.5, grain - 0.5) * near * 9.0 * u;
    vec4 color = fx_capture(px + haze * fx_inside(px, size), size);
    if (fx_outside(px, size)) color *= 1.0 - smoothstep(0.0, 0.2, p);
    float scorch = exp(-max(d - 18.0, 0.0) / 36.0) * heat;
    float charred = (1.0 - smoothstep(10.0, 40.0, d + grain * 16.0)) * heat;
    color.rgb *= mix(vec3(1.0), vec3(0.5, 0.27, 0.12), scorch * 0.85);
    color.rgb *= 1.0 - 0.94 * charred;
    float ember = pow(grain, 5.0) * 2.6 * charred + exp(-abs(d - 1.5) / 2.6) * 1.3;
    color.rgb += burn_fire(ember * power) * color.a * heat * min(ember * 1.4, 1.0) * power;
    color.rgb += fx_edge_color() * color.a * exp(-max(d, 0.0) / 55.0) * 0.2 * heat * power;
    color *= smoothstep(-0.8, 0.8, d);
    // Flames rise from the front. Domain-warped noise climbs faster than the edge.
    float sides = smoothstep(-14.0 * u, 10.0 * u, px.x) * smoothstep(-14.0 * u, 10.0 * u, size.x - px.x);
    vec2 q = px / u;
    q.x += (fx_noise(q / 34.0 + vec2(0.0, time * 1.8)) - 0.5) * 26.0;
    float lick = fx_noise(vec2(q.x / 17.0, q.y / 46.0 + time * 2.6)) * 0.65
        + fx_noise(vec2(q.x / 7.5, q.y / 21.0 + time * 4.4)) * 0.35;
    float height = 28.0 + 95.0 * fx_noise(vec2(q.x / 48.0, time * 0.9));
    float flame = lick * 1.55 - 0.18 - max(d, 0.0) / height;
    flame *= d < 0.0 ? exp(d / 11.0) : 1.0;
    // Only an edge still inside the window can feed a flame or its glow.
    vec2 root = px - dir * d * u;
    float fed = smoothstep(-26.0 * u, 12.0 * u, min(root.y, size.y + 10.0 * u - root.y));
    flame -= (1.0 - fed) * 1.3;
    flame = max(flame, 0.0) * heat * fuel * sides * power;
    float halo = (d < 0.0 ? exp(d / 13.0) : exp(-d / 48.0)) * 0.2 * heat * fuel * fed * sides * power;
    vec4 result = fx_light(color, burn_fire(flame * 1.25) * smoothstep(0.0, 0.3, flame) + fx_edge_color() * halo, smoothstep(0.05, 0.6, flame) * 0.9 + halo * 0.8);
    // Sparks live on rising sheets. Each cell owns one deterministic particle.
    vec3 sparks = vec3(0.0);
    for (int i = 0; i < 3; i++) {
        float layer = float(i);
        vec2 cell = vec2(30.0, 42.0) * (1.0 + 0.35 * layer), s = px / u;
        s.y += time * (46.0 + 24.0 * layer);
        s.x += sin(s.y / 41.0 + layer * 2.1 + time * 0.6) * 9.0;
        vec2 id = floor(s / cell), r = fx_hash2(id + layer * 19.0);
        vec2 delta = s - (id + 0.2 + 0.6 * r) * cell;
        vec2 at = px - delta * u;
        float ahead = (dot(at - size * 0.5, dir) + span * 0.5 - front) / u;
        float alive = step(0.42, fx_hash(id + layer * 7.0 + 71.0)) * smoothstep(-30.0, 5.0, ahead) * exp(-max(ahead, 0.0) / 105.0);
        alive *= smoothstep(-30.0 * u, 0.0, at.y + ahead * u) * step(at.y + ahead * u, size.y + 6.0 * u);
        alive *= step(-20.0 * u, at.x) * step(at.x, size.x + 20.0 * u);
        float radius = 0.9 + 1.1 * r.x, spot = length(delta * vec2(1.0, 0.6));
        float glow = exp(-spot * spot / (radius * radius)) * 1.5 + exp(-spot / (radius * 2.4)) * 0.35;
        sparks += burn_fire(0.75 + 0.5 * r.y) * glow * alive * (0.6 + 0.4 * sin(time * 9.0 + r.y * 40.0));
    }
    float ending = 1.0 - smoothstep(0.9, 1.0, p);
    sparks *= heat * power * ending;
    return fx_light(result, sparks, max(sparks.r, max(sparks.g, sparks.b)) * 0.7) * ending;
}
