// SPDX-License-Identifier: MIT
// Original spark portal: a spinning ring of sparks closes over the window, throwing embers along its tangents.
@MATERIAL@
@FAST_NOISE@
vec3 portal_fire(float t) {
    vec3 base = fx_edge_color();
    return base * mix(base, vec3(1.0), smoothstep(0.25, 1.1, t)) * min(t * 1.6, 1.25) + vec3(1.0, 0.95, 0.85) * max(t - 0.6, 0.0) * 0.8;
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@, time = p * 7.0;
    if (px.x < -260.0 * u || px.x > size.x + 260.0 * u || px.y < -260.0 * u || px.y > size.y + 260.0 * u) return vec4(0.0);
    vec2 focus = vec2(@MATERIAL_X@, @MATERIAL_Y@), middle = mix(size * 0.5, focus * size, smoothstep(0.0, 0.7, p));
    // The ring starts as the ellipse around the window and rounds out as it closes.
    float close = smoothstep(0.02, 0.9, p);
    vec2 half_size = max(max(middle, size - middle), vec2(1.0));
    float round = smoothstep(0.0, 0.75, close), mean = sqrt(half_size.x * half_size.y);
    vec2 axes = mix(half_size, vec2(mean), round) * 1.4142136 * (1.0 - close) * (1.0 + 0.10 * (1.0 - close)) + 1.5 * u;
    float radius = min(axes.x, axes.y);
    vec2 delta = px - middle, disk = delta * radius / axes;
    float away = length(disk), stretch = mix(1.0, length(delta) / max(away, 0.001), 0.6);
    float theta = atan(disk.y, disk.x);
    // Rim noise is sampled on a circle, so it has no seam.
    vec2 spin = vec2(cos(theta - time * 1.5), sin(theta - time * 1.5));
    float rough = (fx_field(spin * 5.0 + 20.0 + time * 0.4) - 0.5) * 7.0 + (fx_field(spin * 17.0 + 60.0 - time) - 0.5) * 5.0;
    float d = (away - radius) * stretch / u + rough * min(radius / (40.0 * u), 1.0);
    float lit = smoothstep(0.0, 0.10, p), ending = 1.0 - smoothstep(0.90, 1.0, p);
    // Inside, the picture bends toward the rim and is lit by it.
    float bend = exp(min(d, 0.0) / 20.0) * lit;
    vec2 pull = delta / max(length(delta), 0.001);
    float twist = 0.5 * bend * close;
    vec2 source = px - pull * bend * 13.0 * u + vec2(-pull.y, pull.x) * twist * 26.0 * u;
    vec4 color = fx_capture(fx_outside(px, size) ? px : source, size);
    if (fx_outside(px, size)) color *= 1.0 - smoothstep(0.0, 0.2, p);
    color.rgb += portal_fire(0.5) * color.a * (exp(min(d, 0.0) / 34.0) * 0.5) * lit * power;
    color.rgb = min(color.rgb, vec3(color.a));
    color *= smoothstep(1.0, -1.0, d);
    // Rim: a hot thread inside a wide glow, broken into rushing brighter arcs.
    float arcs = 0.45 + 1.1 * fx_field(spin * 6.0 + 40.0);
    float thread = exp(-abs(d) / 1.7) * 1.35 + exp(-abs(d) / 6.0) * 0.55, halo = exp(-abs(d) / 26.0) * 0.26;
    vec3 light = portal_fire(thread * arcs) * min(thread * 1.5, 1.0) + fx_edge_color() * halo * arcs;
    // Sparks leave the ring along its tangents. A tangent of a circle keeps the
    // same launch angle, so (launch angle, distance flown) are exact coordinates
    // and every spark needs only the cell that contains the pixel.
    vec2 fall = disk - vec2(0.0, 0.0011 / u * max(away - radius, 0.0) * max(away - radius, 0.0));
    float far = max(length(fall), radius + 0.01), flown = sqrt(far * far - radius * radius);
    float launch = atan(fall.y, fall.x) - acos(clamp(radius / far, 0.0, 1.0));
    float sparks = 0.0;
    if (away > radius - 4.0 * u) for (int i = 0; i < 5; i++) {
        float layer = float(i), count = floor(clamp(radius / u * (0.95 - 0.12 * layer), 18.0, 340.0));
        float turn = launch / 6.2831853 + 1.0 + time * (0.10 + 0.03 * layer);
        float slot = fract(turn) * count, lane = floor(slot);
        vec2 r = fx_rand2(vec2(lane, layer * 13.0 + 2.0));
        float range = (46.0 + 150.0 * r.x * r.x) * (1.0 + 0.2 * layer), rate = 1.6 + 1.3 * r.y;
        float cycle = time * rate + r.x * 9.0, life = fract(cycle);
        // A new launch gets a new brightness; skipping some keeps the ring uneven.
        float awake = step(0.2, fx_rand2(vec2(lane + 7.0, floor(cycle) + layer * 5.0)).x);
        float head = range * (1.0 - (1.0 - life) * (1.0 - life)), tail = 10.0 + 34.0 * (1.0 - life);
        float behind = head - flown / u;
        float across = (slot - lane - 0.3 - 0.4 * r.y) / count * 6.2831853 * far / u;
        float width = mix(1.7, 0.75, life);
        sparks += awake * exp(-across * across / (width * width)) * smoothstep(-1.5, 0.5, behind) * exp(-max(behind, 0.0) / tail) * (1.0 - life * life) * 1.7;
    }
    sparks *= 0.55 + 0.45 * smoothstep(8.0, 40.0, radius / u);
    light += portal_fire(sparks * 0.95) * min(sparks * 1.4, 1.0);
    light *= lit * ending * power;
    // The last moment is a small flash at the center.
    float pop = exp(-pow((p - 0.93) / 0.035, 2.0)), spot = length(delta) / u;
    light += portal_fire(1.0) * pop * (exp(-spot / 7.0) + 0.6 * exp(-abs(delta.y) / (1.6 * u) - spot / 46.0) + 0.6 * exp(-abs(delta.x) / (1.6 * u) - spot / 28.0)) * power;
    return fx_light(color, light, max(light.r, max(light.g, light.b)) * 0.75) * (1.0 - smoothstep(0.97, 1.0, p));
}
