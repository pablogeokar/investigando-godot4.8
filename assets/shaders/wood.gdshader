shader_type spatial;
uniform vec3 base : source_color = vec3(0.23,0.15,0.095);
varying vec3 world;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 p = world.xz;
	if (world.y < -0.7) { p *= 0.19; }
	float wave = p.y * 27.0 + sin(p.x * 0.7 + p.y * 1.6) * 2.0 + sin(0.3 * p.x + p.y * 3.0);
	float grain = sin(wave) * 0.08 + sin(2.3 * wave + sin(p.x)) * 0.06 + sin(0.18 * wave) * 0.1;
	ALBEDO = base * (1.0 + grain);
	ROUGHNESS = 0.42;
}
