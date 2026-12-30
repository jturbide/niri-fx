// SPDX-License-Identifier: MIT
// Original viscous pour: the level drops while drips grow from the lower edge.
// Positive distances are inside. Smooth unions form the menisci at each drip.
@MATERIAL@
float liquid_join(float a, float b, float k) {
    float h = max(k - abs(a - b), 0.0) / k;
    return max(a, b) + h * h * k * 0.25;
}
float liquid_level(float x, float p, vec2 size, float u) {
    float wave = fx_noise(vec2(x / (120.0 * u), 3.0)) * 0.7 + fx_noise(vec2(x / (47.0 * u), 8.0 + p * 1.5)) * 0.3 - 0.5;
    float fill = p / 0.79;
    // Slow start, then a steady drain. The wave vanishes with the endpoints.
    return (size.y + 50.0 * u) * fill * mix(fill, 1.0, 0.08) + wave * 190.0 * u * smoothstep(0.0, 0.45, p);
}
float liquid_field(vec2 px, float level, float p, vec2 size, float u) {
    float wet = smoothstep(0.0, 0.14, p), k = 24.0 * u * wet + 0.01;
    float side = min(px.x, size.x - px.x), slab = -liquid_join(level - px.y, px.y - size.y, k);
    slab = -liquid_join(-slab, -side, k);
    float pitch = 50.0 * u, id = floor(px.x / pitch), drips = -1e4;
    for (int i = -1; i <= 1; i++) {
        float cell = id + float(i);
        vec4 r = vec4(fx_hash2(vec2(cell, 2.0)), fx_hash2(vec2(cell, 6.0)));
        float x = (cell + 0.5 + 0.5 * (r.x - 0.5)) * pitch, width = (6.5 + 9.0 * r.y * r.y) * u;
        if (x < width * 1.4 || x > size.x - width * 1.4) continue;
        float t = clamp((p - 0.03 - 0.2 * r.z) / 0.8, 0.0, 1.0);
        float tip = size.y - 16.0 * u + (90.0 + 300.0 * r.w) * u * t * mix(t, 1.0, 0.3) + 16.0 * u * wet;
        // After the body drains, each strand detaches and gathers into a drop.
        float loose = smoothstep(0.66, 0.97, p + 0.1 * (r.z - 0.5));
        float tail = mix(size.y - 8.0 * u, tip - width * 1.2, loose);
        tip += 60.0 * u * loose * loose;
        float y = clamp(px.y, min(tail, tip), max(tail, tip)), along = (y - tail) / max(tip - tail, 1.0);
        float body = width * mix(0.5, 1.2, along * along) * wet * (1.0 - smoothstep(0.84, 1.0, p));
        drips = max(drips, body - length(px - vec2(x, y)) - 0.7 * smoothstep(0.84, 0.97, p));
    }
    return liquid_join(slab, drips, k);
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@, wet = smoothstep(0.0, 0.2, p);
    vec4 outside = fx_outside(px, size) ? fx_capture(px, size) * (1.0 - smoothstep(0.0, 0.1, p)) : vec4(0.0);
    if (px.x < 0.0 || px.x > size.x || px.y < 0.0 || px.y > size.y + 480.0 * u) return outside;
    float level = max(liquid_level(px.x, p, size, u), 0.0);
    float f = liquid_field(px, level, p, size, u);
    if (f < -1.0) return outside;
    // A rounded rim and slow ripples supply the refractive surface normal.
    float step_px = 1.5, next = max(liquid_level(px.x + step_px, p, size, u), 0.0);
    vec2 slope = (vec2(liquid_field(px + vec2(step_px, 0.0), next, p, size, u), liquid_field(px + vec2(0.0, step_px), level, p, size, u)) - f) / step_px;
    float shoulder = clamp(1.0 - f / (15.0 * u), 0.0, 1.0);
    vec2 flow = vec2(px.x, px.y - level * 0.9) / u, scale = vec2(46.0, 88.0);
    float n = fx_noise(flow / scale + 4.0);
    vec2 ripple = vec2(fx_noise((flow + vec2(4.0, 0.0)) / scale + 4.0), fx_noise((flow + vec2(0.0, 4.0)) / scale + 4.0)) - n;
    vec3 normal = normalize(vec3((-slope * pow(shoulder, 1.4) * 1.7 - ripple * 4.0) * wet, 1.0));
    vec2 source = vec2(px.x, px.y - level) - normal.xy * 9.0 * u * wet;
    source.x += (fx_noise(vec2(flow.x / 70.0, flow.y / 60.0) + 21.0) - 0.5) * 34.0 * u * p;
    // Lower content compresses softly into the drips instead of repeating a row.
    float soft = 60.0 * u, over = source.y - (size.y - soft);
    if (over > 0.0) source.y = mix(source.y, size.y - soft * exp(-over / soft), wet);
    vec4 color = fx_capture(clamp(source, vec2(0.5), max(size - 0.5, vec2(0.5))), size);
    // Rounded source corners must not leave holes in the joined liquid body.
    float whole = fx_capture(clamp(source, vec2(18.0), max(size - 18.0, vec2(18.0))), size).a;
    color = mix(color, color / max(color.a, 0.01) * whole, wet * step(0.05, color.a) * step(px.y, size.y + 480.0 * u));
    float body = color.a;
    // A saturated glow color turns the melting content into tinted metal.
    vec3 tint = fx_edge_color();
    float bright = max(max(tint.r, tint.g), tint.b), vivid = (bright - min(min(tint.r, tint.g), tint.b)) / max(bright, 0.01);
    float metal = vivid * vivid * smoothstep(0.03, 0.5, p) * min(power, 1.0);
    color.rgb = mix(color.rgb, tint * (0.3 * body + 0.7 * dot(color.rgb, vec3(0.299, 0.587, 0.114))), metal);
    vec3 light = normalize(vec3(-0.45, -0.62, 0.64));
    color.rgb *= mix(1.0, clamp(0.3 + 0.7 * dot(normal, light) / light.z, 0.3, 1.25), wet);
    float gloss = pow(max(dot(normal, normalize(light + vec3(0.0, 0.0, 1.0))), 0.0), 60.0);
    // A soft second light wraps the opposite rim, as if lit through the liquid.
    float under = pow(max(dot(normal.xy, vec2(0.55, 0.7)), 0.0), 2.0) * shoulder;
    vec3 sheen = mix(tint, vec3(1.0), 0.75) * gloss * 0.9 + tint * under * 0.38;
    color.rgb = min(color.rgb + sheen * body * wet * power, vec3(body));
    return color * clamp(f + 0.5, 0.0, 1.0) + outside;
}
