vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
//@if DEPTH
    float p = @PROGRESS@;
    return fx_ground(fragments_color(coords_geo, size_geo, p), coords_geo.xy, p);
//@else
    return fragments_color(coords_geo, size_geo, @PROGRESS@);
//@end
}
