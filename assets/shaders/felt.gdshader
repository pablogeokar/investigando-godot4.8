shader_type spatial;
render_mode unshaded;

varying vec2 world;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}
void fragment() {
	vec2 d = max(abs(world) - vec2(15.8, 16.6), vec2(0.0));
	float edge = smoothstep(0.0, 2.8, length(d));
	float grain = fract(52.982 * fract(dot(FRAGCOORD.xy, vec2(0.06711, 0.00584))));
	float vignette = clamp(length(SCREEN_UV - vec2(0.5)) * 1.2, 0.0, 1.0);
	vec3 night = mix(vec3(0.095, 0.157, 0.197), vec3(0.023, 0.033, 0.071), vignette);
	ALBEDO = night * (0.35 + 0.65 * edge) + (grain - 0.5) * 0.016;
}
