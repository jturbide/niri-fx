// SPDX-License-Identifier: MIT
// Original sandfall: the surface erodes from the top and pours into a dune of its own colors.
@MATERIAL@
@FAST_NOISE@
// Tint grains without hiding the colors they came from.
vec4 sand_tint(vec4 color, vec3 tint) {
    float gray = dot(color.rgb, vec3(0.3, 0.59, 0.11));
    vec3 grain = tint * (gray * 0.9 + 0.22 * color.a);
    return vec4(min(mix(color.rgb, grain, 0.72 * @EDGE_SATURATION@), vec3(color.a)), color.a);
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    float middle = size.x * 0.5, base = size.x * 0.5 + 95.0 * u;
    if (abs(px.x - middle) > base + 50.0 * u || px.y < -45.0 * u || px.y > size.y + 45.0 * u) return vec4(0.0);
    float run = clamp(p / 0.74, 0.0, 1.0), started = smoothstep(0.0, 0.12, p);
    float ease = run * run * (1.6 - 0.6 * run), level = mix(-24.0 * u, size.y + 90.0 * u, ease);
    float settle = smoothstep(0.7, 1.0, p), peak = 0.36 * size.y * smoothstep(0.02, 0.95, run) * (1.0 - settle);
    float height = size.y - px.y, pour = (0.16 * size.y + 40.0 * u) * (0.15 + 0.85 * smoothstep(0.0, 0.3, p));
    // Empty air and untouched surface need no grain work at all.
    if (height > peak * 1.15 + 75.0 * u) {
        if (px.y < level - 105.0 * u) return vec4(0.0);
        if (px.y > level + 135.0 * u + max(pour * 1.8, 110.0 * u) && !fx_outside(px, size)) return fx_capture(px, size);
    }
    vec3 tint = fx_edge_color();
    float grain = max(2.3 * u, 1.5);
    vec2 id = floor(px / grain), at = (id + 0.5) * grain, r = fx_rand2(id);
    float across = (at.x - middle) / (size.x * 0.5);
    // Erosion depth below the top edge. Channels run ahead and corners give way first.
    float channel = fx_field(vec2(px.x / (74.0 * u), 2.0)) - 0.5, ripple = fx_field(vec2(px.x / (19.0 * u), p * 5.0)) - 0.5;
    float front = level + (channel * 130.0 + ripple * 26.0 + across * across * across * across * 52.0) * u * started;
    vec4 result = vec4(0.0);
    // Standing surface: loose grains speckle and shade the last stretch before the front.
    float below = px.y - front;
    if (below > -16.0 * u) {
        float crumble = exp(-max(below, 0.0) / (30.0 * u)) * started;
        vec2 look = mix(px, at + (r - 0.5) * 7.0 * u * crumble, step(0.12, crumble));
        vec4 color = fx_capture(look, size);
        if (fx_outside(px, size)) color *= 1.0 - smoothstep(0.0, 0.2, p);
        color.rgb = mix(color.rgb, sand_tint(color, tint).rgb, crumble);
        color.rgb *= 1.0 + (r.x - 0.62) * 0.75 * crumble;
        color *= step(r.y * 34.0 * u - 14.0 * u, below);
        result = color;
    }
    // Dune: rounded slopes, layered with the rows that landed first.
    float flank = clamp(1.05 - sqrt((px.x - middle) * (px.x - middle) + 700.0 * u * u) / (base * (1.0 + 0.12 * settle)), 0.0, 1.0);
    float shape = flank * flank * (1.9 - 0.9 * flank);
    float bump = fx_field(vec2(px.x / (46.0 * u), 9.0 + p * 1.5));
    float dune = peak * shape * (0.86 + 0.28 * bump) + (r.x - 0.5) * 3.0 * u * step(0.001, peak);
    // Curtains of falling grains between the front and the dune.
    float air = 0.0;
    vec2 spark = vec2(0.0);
    float curtain = smoothstep(-26.0 * u, 10.0 * u, below) * (exp(-max(below, 0.0) / pour) - 0.05);
    curtain *= started * (1.0 - smoothstep(0.72, 0.84, p)) * smoothstep(-6.0 * u, 6.0 * u, px.x) * smoothstep(-6.0 * u, 6.0 * u, size.x - px.x);
    if (curtain > 0.0 && height > dune) {
        vec2 stream = smoothstep(0.3, 0.8, fx_field2(vec2(px.x / (13.0 * u), 31.0 + p * 2.0)));
        for (int i = 0; i < 3; i++) {
            float layer = float(i);
            vec2 cell = vec2(2.3, 6.5) * (1.0 + 0.32 * layer) * u, s = px;
            s.y -= p * p * (1500.0 + 520.0 * layer) * u + p * 260.0 * u;
            vec2 key = floor(s / cell), h = fx_rand2(key + 40.0 * layer + 9.0);
            vec2 f = fract(s / cell) - vec2(0.3 + 0.4 * h.y, 0.5);
            float bead = 1.0 - smoothstep(0.25, 0.5, length(f * vec2(1.35, 1.0)));
            float crowd = 0.6 - 0.1 * layer;
            float here = step(h.x, crowd * (i == 1 ? stream.y : stream.x));
            if (bead * here > air) { air = bead * here; spark = h; }
        }
    }
    // Falling grains exist below the front, over the surface, and stop at the dune.
    air *= step(spark.y * 0.55, curtain) * step(dune, height);
    if (air > 0.0) {
        vec4 color = fx_capture(vec2(at.x + (spark.x - 0.5) * 26.0 * u, clamp(front - spark.y * 34.0 * u, 2.0, size.y - 2.0)), size);
        color = sand_tint(color, tint);
        color.rgb = min(color.rgb * (0.95 + 0.6 * spark.y) + (0.05 + 0.09 * spark.y) * color.a, vec3(color.a));
        result = mix(result, color, air);
    }
    if (peak > 3.0 * u && height < dune && height > -r.y * 3.0 * u) {
        float layer = clamp((height + (bump - 0.5) * 30.0 * u + (1.0 - flank) * 14.0 * u) / max(peak * 1.15, 1.0), 0.0, 1.0);
        vec2 look = vec2(middle + (at.x - middle) * size.x / (2.0 * base) + (r.x - 0.5) * 34.0 * u, clamp(min(front, size.y) * layer + (r.y - 0.5) * 22.0 * u, 2.0, size.y - 2.0));
        vec4 color = fx_capture(look, size);
        color = sand_tint(color, tint);
        float slope = clamp((middle - px.x) / (0.16 * base), -1.0, 1.0) * 0.26 + (bump - 0.5) * 0.8;
        float crest = exp(-(dune - height) / (9.0 * u));
        color.rgb *= 0.7 + 0.3 * slope + 0.34 * r.y + 0.3 * crest;
        color.rgb += (0.045 + step(0.992, r.x) * 0.45 * power * (0.5 + 0.5 * sin(p * 50.0 + r.y * 40.0))) * color.a;
        result = min(color, vec4(color.a));
    } else {
        // A soft contact shade grounds the dune on whatever stands behind it.
        float shade = 0.32 * exp(-max(height - dune, 0.0) / (16.0 * u)) * step(1.0, peak) * smoothstep(0.0, 0.1, flank) * step(0.0, height);
        result.rgb *= 1.0 - shade;
    }
    return result * (1.0 - smoothstep(0.93, 1.0, p));
}
