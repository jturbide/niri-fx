// SPDX-License-Identifier: MIT
// Original cracked pane: a crack front, then lit 3D shards with bevelled edges.
@MATERIAL@
// One sine-free hash per lookup: this runs for every nearby shard and pixel.
vec4 glass_hash(vec2 p) {
    vec4 q = fract(vec4(p.xyxy + 3.7) * vec4(0.1031, 0.1030, 0.0973, 0.1099) + niri_random_seed * vec4(0.71, 0.37, 0.53, 0.19));
    q += dot(q, q.wzxy + 33.33);
    return fract((q.xxyz + q.yzzw) * q.zywx);
}
vec2 glass_site(vec2 cell, vec2 grid, vec2 size) {
    // This jitter bound keeps every nearest site inside the 3 x 3 neighborhood.
    return (cell + 0.5 + 0.64 * (glass_hash(cell).xy - 0.5)) / grid * size;
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    if (px.x < -190.0 * u || px.x > size.x + 190.0 * u || px.y < -120.0 * u || px.y > size.y + 480.0 * u) return vec4(0.0);
    vec2 impact = vec2(@MATERIAL_X@, @MATERIAL_Y@) * size;
    float extent = length(max(impact, size - impact)), crack = extent * 1.15 * smoothstep(0.0, 0.24, p);
    vec2 grid = size.x > size.y ? vec2(7.0, 4.0) : vec2(4.0, 7.0), pitch = size / grid;
    float bound = length(pitch) * 0.88, depth = 760.0 * u;
    vec3 light = normalize(vec3(-0.42, -0.55, 0.72)), tint = fx_edge_color();
    vec4 result = vec4(0.0);
    if (fx_outside(px, size)) result = fx_capture(px, size) * (1.0 - smoothstep(0.0, 0.22, p));
    // Every point of the pane is within .82 pitch diagonals of its own site, and
    // turning such a shard under this perspective enlarges it by at most 1/sqrt(1 - k²).
    float shard = bound * 0.932 + 2.0, k = min(shard / depth, 0.9);
    float reach = min(shard * inversesqrt(1.0 - k * k), bound * 1.2);
    // No shard can have travelled farther than this, and all of them fly away
    // from the impact before they fall, so most cells need no work.
    float latest = clamp((p - 0.2) / 0.48, 0.0, 1.0);
    float spread = 120.0 * u * (2.0 - latest) * latest, drop = 470.0 * u * latest * latest;
    vec2 beyond = step(impact, px) * spread, before = spread - beyond;
    vec2 low = max(ceil((px - reach - beyond - vec2(0.0, drop)) / pitch - 0.82), 0.0);
    vec2 high = min(floor((px + reach + before) / pitch - 0.18), grid - 1.0);
    vec2 cell = low - vec2(1.0, 0.0);
    for (int i = 0; i < 28; i++) {
        cell.x += 1.0;
        if (cell.x > high.x) cell = vec2(low.x, cell.y + 1.0);
        if (cell.y > high.y || low.x > high.x) break;
        vec2 site = glass_site(cell, grid, size), away = site - impact;
        float sideways = px.x - site.x;
        if (abs(sideways) > spread + reach || sideways * away.x < -reach * abs(away.x)) continue;
        vec4 r = glass_hash(cell + 61.0);
        float release = 0.2 + 0.24 * length(away) / extent + 0.08 * r.x;
        float t = clamp((p - release) / 0.48, 0.0, 1.0);
        if (t >= 1.0) continue;
        // Pieces burst outward, slow, then gravity takes over.
        vec2 move = normalize(away + 0.01) * (55.0 + 65.0 * r.y) * (2.0 - t) * t * u;
        move.y += (390.0 + 80.0 * r.z) * t * t * u;
        vec2 rel = px - site - move;
        if (dot(rel, rel) > reach * reach) continue;
        // Invert rotation about an in-plane axis under perspective.
        float turn = (r.x > 0.5 ? 1.0 : -1.0) * (1.4 + 2.6 * r.w) * t, a = r.z * 6.2831853;
        float ct = cos(turn), st = sin(turn), z = 1.0 - 0.18 * t;
        vec2 axis = vec2(cos(a), sin(a)), cross_axis = vec2(-axis.y, axis.x);
        vec2 local = vec2(dot(rel, axis), dot(rel, cross_axis)) / z;
        float divisor = depth * ct - local.y * st;
        if (abs(divisor) < depth * 0.03) continue;
        float v = local.y * depth / divisor, w = local.x * (depth + v * st) / depth;
        vec2 s = site + axis * w + cross_axis * v;
        vec2 nearby = abs(s / pitch - cell - 0.5);
        if (max(nearby.x, nearby.y) > 1.2) continue;
        float edge = 1e4;
        // Direct neighbors come first: they reject most pixels within a step or two.
        vec2 toward = vec2(s.x < site.x ? -1.0 : 1.0, s.y < site.y ? -1.0 : 1.0);
        for (int j = 0; j < 8; j++) {
            vec2 offset = j == 0 ? vec2(1.0, 0.0) : j == 1 ? vec2(0.0, 1.0) : j == 2 ? vec2(-1.0, 0.0) : j == 3 ? vec2(0.0, -1.0)
                : j == 4 ? vec2(1.0) : j == 5 ? vec2(1.0, -1.0) : j == 6 ? vec2(-1.0, 1.0) : vec2(-1.0);
            offset *= toward;
            vec2 other = cell + offset;
            if (any(lessThan(other, vec2(0.0))) || any(greaterThanEqual(other, grid))) continue;
            vec2 b = glass_site(other, grid, size);
            edge = min(edge, dot((site + b) * 0.5 - s, normalize(b - site)));
            if (edge < -1.5) break;
        }
        // Before release, coverage must meet exactly along shared edges.
        if (edge < -1.5) continue;
        float seam = t > 0.0 ? clamp(edge / max(abs(ct), 0.25) + 0.5, 0.0, 1.0) : step(0.0, edge);
        float cover = seam * fx_inside(s, size);
        if (cover <= 0.0) continue;
        float reached = smoothstep(0.0, 26.0 * u, crack - length(s - impact));
        vec3 normal = normalize(vec3(-cross_axis * st, ct) + vec3((s - site) / (520.0 * u) + (r.xy - 0.5) * 0.24, 0.0) * reached);
        vec2 bend = (r.zw - 0.5) * 9.0 * u * reached * (1.0 + t);
        vec2 look = clamp(s + bend, vec2(0.5), max(size - 0.5, vec2(0.5)));
        vec4 color = fx_capture(mix(s, look, step(0.001, reached)), size);
        // Bevels disperse the source slightly instead of painting a flat outline.
        float bevel = exp(-max(edge, 0.0) / (3.2 * u)) * reached;
        if (bevel > 0.02) {
            color.r = mix(color.r, fx_capture(look + normal.xy * 9.0 * u, size).r, bevel * 0.8);
            color.b = mix(color.b, fx_capture(look - normal.xy * 9.0 * u, size).b, bevel * 0.8);
        }
        color.rgb *= 1.0 - 0.42 * exp(-max(edge, 0.0) / (1.1 * u)) * reached;
        float body = color.a;
        float facing = dot(normal * (ct < 0.0 ? -1.0 : 1.0), light);
        color.rgb *= mix(1.0, 0.62 + 0.52 * max(facing, 0.0), reached);
        color.rgb = mix(color.rgb, color.rgb * 0.45 + tint * 0.1 * body, ct < 0.0 ? 0.7 : 0.0);
        float shine = pow(max(facing, 0.0), 40.0) * reached;
        float streak = pow(max(1.0 - abs(dot(s - site, normalize(vec2(0.7, 1.0))) / (bound * 0.55) + r.y - 0.5 - (t - 0.3) * 1.6), 0.0), 7.0) * smoothstep(0.0, 0.12, t);
        vec3 lit = mix(tint, vec3(1.0), 0.65) * (shine * 0.5 + streak * 0.32)
            + mix(tint, vec3(1.0), 0.4) * bevel * (0.22 + 0.6 * pow(max(dot(normalize(normal.xy + 0.001), -light.xy), 0.0), 2.0) + shine);
        color.rgb = min(color.rgb + lit * body * power, vec3(max(body, 0.001)));
        color *= cover * (1.0 - smoothstep(0.62, 1.0, t));
        result += color * (1.0 - result.a);
        if (result.a > 0.995) break;
    }
    // The fracture travels as a brief ring of light, with fine glass dust after it.
    float ring = length(px - impact) - crack, live = 1.0 - smoothstep(0.1, 0.27, p);
    live *= smoothstep(0.0, 0.05, p);
    float web = exp(-abs(ring) / (7.0 * u)) * live * fx_inside(px, size) + exp(-length(px - impact) / (34.0 * u)) * live;
    result = fx_light(result, mix(tint, vec3(1.0), 0.6) * web * 0.55 * power, web * 0.3);
    vec3 dust = vec3(0.0);
    if (p < 0.2 || p > 0.97) return result * (1.0 - smoothstep(0.92, 1.0, p));
    for (int i = 0; i < 2; i++) {
        float layer = float(i), fall = p * p * (330.0 + 170.0 * layer);
        vec2 cell_size = vec2(27.0, 31.0) * (1.0 + 0.4 * layer), s = px / u - vec2(0.0, fall);
        vec2 id = floor(s / cell_size);
        vec4 seed = glass_hash(id + layer * 31.0);
        if (seed.z < 0.55) continue;
        vec2 r = seed.xy;
        vec2 delta = s - (id + 0.2 + 0.6 * r) * cell_size, home = (s - delta) * u;
        float born = 0.22 + 0.24 * length(home - impact) / extent;
        float alive = smoothstep(born, born + 0.06, p) * (1.0 - smoothstep(born + 0.2, born + 0.5, p)) * fx_inside(home, size);
        float twinkle = pow(0.5 + 0.5 * sin(p * 60.0 * (0.5 + r.x) + r.y * 40.0), 3.0);
        float spot = length(delta);
        dust += mix(tint, vec3(1.0), 0.7) * (exp(-spot * spot / 1.6) + exp(-spot / 3.0) * 0.3) * alive * twinkle;
    }
    dust *= power;
    return fx_light(result, dust, dust.g * 0.7) * (1.0 - smoothstep(0.92, 1.0, p));
}
