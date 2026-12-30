// SPDX-License-Identifier: MIT
// Pointy hexagons on an axial lattice. Inverse affine flight and a bounded
// lookup keep work independent of the number of cells in the window.
@NOISE@
//@if DEPTH
@DEPTH_HELPERS@
//@end
vec4 hex_texture(vec2 uv) {
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(1.0)))) return vec4(0.0);
    return texture2D(niri_tex, (niri_geo_to_tex * vec3(uv, 1.0)).xy);
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
//@if DEPTH
    if (p <= 0.0) return fx_capture(coords_geo.xy);
//@else
    if (p <= 0.0) return hex_texture(coords_geo.xy);
//@end
    if (p >= 1.0) return vec4(0.0);
    vec2 size = max(size_geo.xy, vec2(1.0));
    vec2 pixel = coords_geo.xy * size, origin = size * 0.5;
    float radius = @HEX_SIZE@;
    float flight = p * p * (3.0 - 2.0 * p);
    float scale = 1.0 + @HEX_SPREAD@ * flight;
    if (@HEX_DIRECTION@ == 1) scale = exp(-1.4 * @HEX_SPREAD@ * flight);
    vec2 guess = origin + (pixel - origin) / scale;
    vec2 axial = vec2((guess.x / 1.73205080757 - guess.y / 3.0) / radius,
                      guess.y * 2.0 / (3.0 * radius));
    vec2 candidate = floor(axial);
    vec4 result = vec4(0.0);
    // A circumradius plus <= .45 radius of drift maps to <1.68 axial units.
    // Center offset from floor adds <1; offsets -2..2 cover both directions.
    // Within that limit, visit only the cells whose piece can reach this pixel:
    // the last ones to leave are the largest, and all shrink as they spread.
    float late_time = clamp((p - @HEX_STAGGER@) / (1.0 - @HEX_STAGGER@), 0.0, 1.0);
    float reach = min(1.0, 1.0 / scale) * (1.0 - 0.35 * smoothstep(0.0, 0.7, late_time))
                * (1.0 - 0.95 * smoothstep(0.65, 1.0, late_time));
//@if DEPTH
    // Contact shadows extend 1.305 radii.
    reach *= 1.31;
//@end
    reach = radius * (reach + 0.45 * flight + 0.002);
    float first = max(ceil((guess.y - reach) / (1.5 * radius)), candidate.y - 2.0);
    float last = min(floor((guess.y + reach) / (1.5 * radius)), candidate.y + 2.0);
    // Front to back: once a pixel is covered, nothing behind it is visible.
    for (int y = 0; y < 5; y++) {
      float row = last - float(y);
      if (row < first || result.a > 0.999) break;
      float rise = guess.y - 1.5 * radius * row;
      float chord = sqrt(max(reach * reach - rise * rise, 0.0));
      vec2 columns = (vec2(guess.x) + vec2(-chord, chord)) / (1.73205080757 * radius) - row * 0.5;
      columns = vec2(max(ceil(columns.x - 0.001), candidate.x - 2.0), min(floor(columns.y + 0.001), candidate.x + 2.0));
      for (int x = 0; x < 5; x++) {
        vec2 cell = vec2(columns.y - float(x), row);
        if (cell.x < columns.x || result.a > 0.999) break;
        vec2 center = radius * vec2(1.73205080757 * (cell.x + cell.y * 0.5), 1.5 * cell.y);
        if (any(lessThan(center, vec2(-radius))) || any(greaterThan(center, size + radius))) continue;
        float random = fx_hash(cell), angle = random * 6.2831853;
        float local_time = clamp((p - @HEX_STAGGER@ * random) / (1.0 - @HEX_STAGGER@), 0.0, 1.0);
        // Keep the hexagonal silhouettes readable through most of the journey.
        float shrink = min(1.0, scale) * (1.0 - 0.35 * smoothstep(0.0, 0.7, local_time))
                       * (1.0 - 0.95 * smoothstep(0.65, 1.0, local_time));
        vec2 drift = vec2(cos(angle), sin(angle)) * radius * 0.45 * flight * scale;
        vec2 delta = pixel - (origin + (center - origin) * scale + drift);
//@if DEPTH
        // Mostly clipped border cells would cast shadows of pieces nobody sees.
        if (all(greaterThan(center, vec2(0.0))) && all(lessThan(center, size)))
            fx_drop(delta, 1.6 * radius * shrink, smoothstep(0.0, 0.5, local_time) * (1.0 - smoothstep(0.65, 1.0, local_time)), center / size);
//@end
        if (dot(delta, delta) > radius * radius * shrink * shrink) continue;
//@if DEPTH
        float tilt = fx_tumble(fract(random * 7.0), local_time);
        delta = fx_tilt(delta, random, tilt);
//@end
        float spin = radians(@HEX_SPIN@) * (random * 2.0 - 1.0) * flight;
        float c = cos(spin), s = sin(spin);
        vec2 local = mat2(c, -s, s, c) * delta / shrink;
        vec2 a = abs(local);
        float edge = radius * 0.86602540378 - max(a.x, dot(a, vec2(0.5, 0.86602540378)));
        if (edge < 0.0) continue;
        float coverage = mix(1.0, smoothstep(0.0, 0.8, edge * shrink), smoothstep(0.0, 0.08, p));
        vec4 color = hex_texture((center + local) / size) * coverage * (1.0 - smoothstep(0.65, 1.0, local_time));
//@if DEPTH
        color = fx_shade(color, tilt);
//@end
        result += color * (1.0 - result.a);
      }
    }
//@if DEPTH
    return fx_ground(result, coords_geo.xy, p);
//@else
    return result;
//@end
}
