// SPDX-License-Identifier: MIT
// Original NiriFX travelling shock front, radial ripples and planar wave folds.
@NOISE@
//@if DEPTH
@DEPTH_HELPERS@
//@end
vec4 distortion_vortex(vec3 coords_geo, vec3 size_geo, float p) {
    vec2 size = max(size_geo.xy, vec2(1.0));
    vec2 origin = vec2(@DISTORTION_X@, @DISTORTION_Y@);
    float flight = smoothstep(0.0, 1.0, p);
    // A positive uniform scale followed by a radius-dependent rotation has
    // an exact inverse: undo the scale, recover the unchanged source radius,
    // then undo its rotation. No iterative search or folded radial mapping.
    float scale = 1.0 - @DISTORTION_CONTRACT@ * flight; // >= .05
    vec2 delta = (coords_geo.xy - origin) * size / scale;
    float radius = max(length(max(origin, 1.0 - origin) * size), 1.0);
    float angle = radians(@DISTORTION_TWIST@) * flight
                * exp(-@DISTORTION_FALLOFF@ * length(delta) / radius);
    float c = cos(angle), s = sin(angle);
    vec2 source = origin + vec2(c * delta.x + s * delta.y, -s * delta.x + c * delta.y) / size;
    if (p <= 0.0) source = coords_geo.xy;
//@if DEPTH
    // The sheet dips toward the vortex: one wall faces the light, the other
    // turns away, and the captured border and shadow wind in with the content.
    float wall = length(delta) / radius;
    float dip = flight * exp(-@DISTORTION_FALLOFF@ * wall) * smoothstep(0.0, 0.25, wall);
    float facing = dot(coords_geo.xy - origin, vec2(-0.45, -0.89) * size) / max(length((coords_geo.xy - origin) * size), 1.0);
    vec4 sheet = fx_shade(fx_capture(source), clamp(-1.5 * dip * facing, -0.8, 0.8) * FX_DEPTH);
    return sheet * (1.0 - smoothstep(@DISTORTION_FADE@, 1.0, p));
//@else
    if (any(lessThan(source, vec2(0.0))) || any(greaterThanEqual(source, vec2(1.0)))) return vec4(0.0);
    // Closing keeps winding inward until transparent; opening retraces that
    // path. Logical-pixel rotation preserves proportions on wide/tall windows.
    return texture2D(niri_tex, (niri_geo_to_tex * vec3(source, 1.0)).xy)
         * (1.0 - smoothstep(@DISTORTION_FADE@, 1.0, p));
//@end
}
vec4 distortion_color(vec3 coords_geo, vec3 size_geo, float p) {
    if (p >= 1.0) return vec4(0.0);
    if (@DISTORTION_MODE@ == 4) return distortion_vortex(coords_geo, size_geo, p);
    vec2 uv = coords_geo.xy, size = max(size_geo.xy, vec2(1.0));
    vec2 origin = vec2(@DISTORTION_X@, @DISTORTION_Y@);
    // Radial distances use logical pixels, keeping circular fronts circular
    // on wide windows. The farthest corner bounds the complete sweep.
    vec2 delta = (uv - origin) * size;
    float radius = max(length(max(origin, 1.0 - origin) * size), 1.0);
    float distance = length(delta), phase = p * @DISTORTION_CYCLES@ * 6.2831853;
    vec2 direction = delta / max(distance, 0.001);
    float attenuation = exp(-@DISTORTION_FALLOFF@ * distance / radius);
    float wave = sin(distance / @DISTORTION_WAVELENGTH@ * 6.2831853 - phase);
    float envelope = sin(p * 3.14159265);
    float mask = 1.0 - smoothstep(@DISTORTION_FADE@, 1.0, p);
    // Shockwave concentrates displacement around a travelling front; the
    // other modes distort the whole texture and use the independent fade.
    if (@DISTORTION_MODE@ == 0) {
        float front = mix(-@DISTORTION_WIDTH@, radius + @DISTORTION_WIDTH@, p);
        float offset = distance - front;
        envelope *= exp(-pow(offset / @DISTORTION_WIDTH@, 2.0) * 3.0);
        wave = sin(offset / @DISTORTION_WAVELENGTH@ * 6.2831853 - phase);
        mask = smoothstep(front - @DISTORTION_WIDTH@ * 0.5, front + @DISTORTION_WIDTH@ * 0.5, distance);
    }
    if (@DISTORTION_MODE@ == 2) {
        float angle = radians(@DISTORTION_ANGLE@);
        vec2 axis = vec2(cos(angle), sin(angle));
        direction = vec2(-axis.y, axis.x);
        wave = sin(dot(delta, axis) / @DISTORTION_WAVELENGTH@ * 6.2831853 - phase);
    }
    // Pull from source coordinates rather than pushing pixels forward. Samples
    // outside geometry return transparent instead of stretching edge texels.
    vec2 source = uv - direction * wave * @DISTORTION_STRENGTH@ * envelope * attenuation / size;
    if (@DISTORTION_MODE@ == 3) {
        // Discrete, seeded signal intervals are intentional. They do not depend
        // on frame rate; reopening retraces exactly the same corrupted bands.
        float row = floor(uv.y * @GLITCH_BANDS@);
        float tick = floor(p * @DISTORTION_CYCLES@ * 12.0);
        float noise = fx_hash(vec2(row, tick));
        float gate = step(0.38, noise);
        source = uv + vec2((noise * 2.0 - 1.0) * @DISTORTION_STRENGTH@ * envelope * gate / size.x, 0.0);
    }
    if (p <= 0.0) { source = uv; mask = 1.0; }
//@if DEPTH
    vec4 color = fx_capture(source);
    if (any(lessThan(source, vec2(0.0))) || any(greaterThanEqual(source, vec2(1.0)))) return color * mask;
    if (@DISTORTION_MODE@ != 3)
        color = fx_shade(color, clamp(wave * envelope * attenuation * dot(direction, vec2(-0.45, -0.89)), -0.8, 0.8) * FX_DEPTH);
//@else
    if (any(lessThan(source, vec2(0.0))) || any(greaterThanEqual(source, vec2(1.0)))) return vec4(0.0);
    vec4 color = texture2D(niri_tex, (niri_geo_to_tex * vec3(source, 1.0)).xy);
//@end
    if (@DISTORTION_MODE@ == 3 && @GLITCH_CHROMA@ > 0.0 && p > 0.0) {
        vec2 shift = vec2(@GLITCH_CHROMA@ * envelope * 5.0 / size.x, 0.0);
        vec4 red = texture2D(niri_tex, (niri_geo_to_tex * vec3(clamp(source + shift, 0.0, 1.0), 1.0)).xy);
        vec4 blue = texture2D(niri_tex, (niri_geo_to_tex * vec3(clamp(source - shift, 0.0, 1.0), 1.0)).xy);
        // Retain source alpha: color separation must not paint transparent CSD.
        color.rgb = min(vec3(red.r, color.g, blue.b), vec3(color.a));
    }
    return color * mask;
}

@ACTION_ENTRY@
