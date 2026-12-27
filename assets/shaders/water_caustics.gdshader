shader_type spatial;
render_mode specular_schlick_ggx;
varying vec3 world;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 p = world.xz * 9.0;
	float a = sin(p.x + sin(p.y * 0.71 + TIME) + TIME * 0.8);
	float b = sin(p.y + sin(p.x * 0.65 - TIME * 0.9) - TIME * 0.4);
	float caustic = pow(1.0 - abs(a + b) * 0.5, 8.0);
	vec3 water = mix(vec3(0.012,0.21,0.29), vec3(0.12,0.83,0.75), 0.35 + 0.15 * a + caustic * 0.46);
	ALBEDO = water;
	EMISSION = water * 0.38;
	NORMAL = normalize(NORMAL + vec3(a, b, 0.0) * 0.08);
	ROUGHNESS = 0.18;
}
