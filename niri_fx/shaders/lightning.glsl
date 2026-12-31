// SPDX-License-Identifier: MIT
// Original lightning strike: a bolt hits the window, current races across it, and the charge carves it apart.
@MATERIAL@
@FAST_NOISE@
vec3 bolt_light(float t) {
    return fx_edge_color() * min(t, 1.4) + vec3(1.0) * smoothstep(0.45, 1.5, t) * 0.95;
}
// Distance to branching current: the level lines of drifting noise. Dividing by
// the slope keeps every filament equally thin.
float bolt_web(vec2 q, float shift) {
    vec2 warp = fx_field2(q * 2.7 + shift * 1.7 + 11.0) - 0.5;
    q += warp * 0.34;
    vec2 n = fx_field2(q + vec2(0.0, shift)), e = vec2(0.04, 0.0);
    vec2 slope = vec2(fx_field(q + e.xy + vec2(0.0, shift)) - n.x, fx_field(q + e.yx + vec2(0.0, shift)) - n.x) / e.x;
    return abs(n.x - 0.5) / max(length(slope), 0.35);
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    vec2 impact = vec2(@MATERIAL_X@, 0.0) * size;
    if (px.x < -120.0 * u || px.x > size.x + 120.0 * u || px.y < -420.0 * u || px.y > size.y + 120.0 * u) return vec4(0.0);
    vec2 delta = px - impact;
    float radius = length(size * vec2(max(@MATERIAL_X@, 1.0 - @MATERIAL_X@), 1.0)), away = length(delta) / radius;
    // Charge spreads from the impact, then opens the window along its own paths.
    float struck = smoothstep(0.05, 0.10, p), wave = (p - 0.07) / 0.30;
    float charge = smoothstep(0.0, 0.16, wave * 1.15 - away) * (1.0 - smoothstep(0.9, 1.0, p));
    float opened = clamp((p - 0.24 - away * 0.26) / 0.50, 0.0, 1.0);
    float web = bolt_web(px / (92.0 * u), 3.0), scale = 92.0;
    float gap = web * scale, islands = fx_field(px / (24.0 * u) + 31.0);
    float jag = fx_field(px / (7.0 * u) + 71.0) - 0.5;
    float cut = opened * opened * (62.0 + 44.0 * islands) + (jag * 13.0 + (islands - 0.5) * 16.0) * smoothstep(0.0, 0.3, opened) - 0.6;
    float d = gap - cut;
    // The window: a brief flash, then a shiver that follows the current.
    vec2 shiver = (fx_field2(vec2(px.y / (5.0 * u), floor(p * 46.0) * 3.7)) - 0.5) * vec2(11.0, 0.0) * charge * (0.25 + 0.75 * exp(-gap / 12.0)) * u;
    vec4 color = fx_capture(px + shiver * fx_inside(px, size), size);
    if (fx_outside(px, size)) color *= 1.0 - smoothstep(0.05, 0.22, p);
    float flash = struck * exp(-max(p - 0.08, 0.0) / 0.055) + 0.5 * exp(-pow((p - 0.21) / 0.022, 2.0));
    color.rgb = mix(color.rgb, (color.rgb * 0.35 + fx_edge_color() * 0.35 + 0.4) * color.a, min(flash * 0.62 * power, 0.85) * exp(-away * 1.3));
    float inside = fx_inside(px, size);
    float front = exp(-pow((wave * 1.15 - away) / 0.09, 2.0)) * step(p, 0.45);
    float crawl = 0.45 + 0.55 * fx_field(px / (40.0 * u) + vec2(p * 26.0, 7.0));
    float current = (exp(-gap / 1.3) * 1.5 + exp(-gap / 7.5) * 0.42) * charge * crawl;
    // Finer, short-lived arcs jump between the main paths.
    float tick = p * 17.0, web2 = bolt_web(px / (44.0 * u) + 50.0, floor(tick) * 5.3) * 44.0;
    float jump = exp(-web2 / 0.9) * sin(fract(tick) * 3.14159265) * step(0.55, fx_field(px / (70.0 * u) + floor(tick) * 9.1)) * charge;
    // The window darkens while current runs, so arcs also read on white pages.
    color.rgb *= 1.0 - 0.5 * charge * (1.0 - 0.5 * exp(-gap / 5.0));
    // What is left overcharges: it turns into the light that consumes it.
    float hot = smoothstep(0.30, 0.95, opened);
    color.rgb = mix(color.rgb, (fx_edge_color() * 0.85 + color.rgb * 0.4 + 0.12 * hot) * color.a, hot * 0.9 * min(power, 1.0));
    vec3 glow = bolt_light(current + jump * 1.1) * min(current + jump, 1.0) + fx_edge_color() * (front * 0.5 + 0.10 * charge);
    float rim = exp(-abs(d) / 1.6) * 1.5 + exp(-abs(d) / 8.0) * 0.5;
    float live = smoothstep(0.0, 0.06, opened) * (1.0 - smoothstep(0.8, 1.0, opened));
    color.rgb = color.rgb + glow * color.a * power * (1.0 - live * 0.7) + bolt_light(rim) * live * color.a * power * min(rim, 1.0);
    color.rgb = min(color.rgb, vec3(color.a));
    color *= smoothstep(-0.8, 0.8, d) * (1.0 - smoothstep(0.82, 1.0, opened));
    // Arcs still cross the openings for a moment after the picture has gone.
    float bridge = jump * live * inside * (1.0 - color.a) + exp(-abs(d) / 9.0) * 0.28 * live * inside * step(d, 0.0);
    vec3 light = bolt_light(bridge * 1.2) * min(bridge, 1.0);
    // The bolt itself: a jagged path that ends exactly on the window's top edge,
    // with one restrike. Side branches leave it and die out.
    if (px.y < 26.0 * u && p < 0.36) {
        float up = max(-px.y / u, 0.0), seed = p < 0.17 ? 0.0 : 9.0;
        float pulse = smoothstep(0.015, 0.05, p) * (1.0 - smoothstep(0.08, 0.165, p)) + 0.75 * smoothstep(0.172, 0.19, p) * (1.0 - smoothstep(0.2, 0.33, p));
        float free = smoothstep(0.0, 90.0, up);
        float path = ((fx_field(vec2(up / 88.0 + seed, 2.0)) - 0.5) * 150.0 + (fx_field(vec2(up / 25.0 + seed, 6.0)) - 0.5) * 52.0) * free
            + (fx_field(vec2(up / 8.0 + seed, 8.0)) - 0.5) * 15.0 * min(up / 12.0, 1.0);
        float x = delta.x / u - path, reach = step(up, 400.0 * smoothstep(0.0, 0.06, p) + 400.0 * step(0.17, p) + 40.0);
        float line = abs(x), width = 1.5 + 1.2 * pulse;
        float bolt = exp(-line / width) * 1.9 + exp(-line / 9.0) * 0.5 + exp(-line / 42.0) * 0.16;
        for (int i = 0; i < 3; i++) {
            float k = float(i), start = 95.0 + 95.0 * k + 40.0 * fx_rand2(vec2(k, seed)).x, side = mod(k + seed, 2.0) < 0.5 ? 1.0 : -1.0;
            float drop = start - up;
            if (drop < 0.0 || drop > 90.0) continue;
            float limb = side * drop * 0.72 + (fx_field(vec2(up / 14.0 + k * 7.0, seed + 3.0)) - 0.5) * 30.0 * min(drop / 20.0, 1.0);
            bolt += (exp(-abs(x - limb) / 1.0) * 1.1 + exp(-abs(x - limb) / 7.0) * 0.25) * (1.0 - drop / 90.0);
        }
        float fade = 1.0 - smoothstep(250.0, 410.0, up);
        bolt *= pulse * reach * fade * (px.y > 0.0 ? exp(-px.y / (9.0 * u)) : 1.0);
        light += bolt_light(bolt) * min(bolt, 1.0);
        float splash = exp(-length(delta) / (30.0 * u)) * pulse;
        light += bolt_light(splash) * splash;
    }
    light *= power;
    return fx_light(color, light, max(light.r, max(light.g, light.b)) * 1.15);
}
