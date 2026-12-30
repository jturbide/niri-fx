// SPDX-License-Identifier: MIT
// Original billowing smoke: the picture softens into its own colors, then drifts off as lit, thinning clouds.
@MATERIAL@
@FAST_NOISE@
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    if (px.x < -150.0 * u || px.x > size.x + 150.0 * u || px.y < -290.0 * u || px.y > size.y + 60.0 * u) return vec4(0.0);
    // Everything rides one rising frame, so clouds keep their identity as they climb.
    float rise = 190.0 * p * p;
    vec2 q = px / u + vec2(0.0, rise);
    float late = fx_field(q / 170.0 + 5.0) * 0.6 + clamp(q.y * u / size.y, 0.0, 1.0) * 0.4;
    float loose = clamp(p * 2.0 - late * 1.05, 0.0, 1.35);
    if (loose <= 0.0) {
        vec4 still = fx_capture(px, size);
        return fx_outside(px, size) ? still * (1.0 - smoothstep(0.0, 0.3, p)) : still;
    }
    float soft = smoothstep(0.0, 0.7, loose), churn = p * 1.7;
    // Curling the lookup of each octave by the previous one rolls the billows.
    vec2 a = fx_field2(q / 88.0 + vec2(0.0, churn * 0.5)) - 0.5;
    vec2 b = fx_field2((q + a * 70.0) / 37.0 + vec2(3.0, churn)) - 0.5;
    vec2 c = fx_field2((q + a * 70.0 + b * 34.0) / 15.0 + vec2(8.0, churn * 1.6)) - 0.5;
    float fine = fx_field((q + b * 40.0 + c * 14.0) / 6.0 + churn * 2.0) - 0.5;
    float dense = 0.5 + a.x * 0.62 + b.x * 0.5 + c.x * 0.3 + fine * 0.14;
    // Coverage thins as a wide soft ramp, leaving wisps where the smoke was thickest.
    float gone = loose * 0.98 - 0.34, veil = smoothstep(gone - 0.3, gone + 0.34, dense);
    if (veil < 0.004) return vec4(0.0);
    // Blur the picture along the swirl. Spread taps never show a sharp warped copy.
    vec2 source = px + (vec2(0.0, rise) * soft + (a * 84.0 + b * 32.0 + c * 9.0) * soft * (0.5 + loose)) * u;
    float spread = 30.0 * soft * u, shadow = 1.0 - smoothstep(0.0, 0.3, p);
    vec4 color = fx_capture(source, size) * (fx_outside(source, size) ? shadow : 1.0);
    if (spread > 0.5) {
        // A fixed golden spiral blurs evenly; turning it per pixel would look hairy.
        vec2 ray = vec2(0.36, 0.0);
        for (int i = 0; i < 10; i++) {
            vec2 at = source + ray * spread;
            color += fx_capture(at, size) * (fx_outside(at, size) ? shadow : 1.0);
            ray = mat2(-0.7374, 0.6755, -0.6755, -0.7374) * ray * 1.118;
        }
        color /= 11.0;
    }
    // Soft light from the upper left: compare density with the cloud toward the light.
    vec2 toward = q + vec2(-10.0, -15.0);
    float shade = a.x * 0.62 + b.x * 0.5 - (fx_field(toward / 88.0 + vec2(0.0, churn * 0.5)) - 0.5) * 0.62
        - (fx_field((toward + a * 70.0) / 37.0 + vec2(3.0, churn)) - 0.5) * 0.5;
    float lit = clamp(0.5 + shade * 1.5 + c.x * 0.35, 0.0, 1.0);
    float gray = dot(color.rgb, vec3(0.3, 0.59, 0.11));
    vec3 body = mix(vec3(gray), color.rgb, 0.8) * mix(vec3(1.0), fx_edge_color(), 0.6 * @EDGE_SATURATION@ * @EDGE_SATURATION@) * 0.8 + mix(vec3(0.75), fx_edge_color(), 0.3 + 0.6 * @EDGE_SATURATION@) * color.a * (0.1 + 0.3 * lit * power);
    color.rgb = mix(color.rgb, min(body * mix(0.7, 1.3, lit), vec3(color.a)), soft);
    color *= mix(1.0, veil * mix(1.0, 0.82, soft), smoothstep(0.0, 0.35, loose));
    return color * (1.0 - smoothstep(0.74, 1.0, p));
}
