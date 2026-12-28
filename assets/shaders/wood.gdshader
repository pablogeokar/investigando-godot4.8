shader_type spatial;

uniform sampler2D wood : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 world;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	if (abs(p.y) > 14.55) { p = p.yx; }
	vec2 uv = vec2(p.x + world.y, p.y) / vec2(3.7, 8.2);
	ALBEDO = texture(wood, uv).rgb * vec3(1.84, 1.72, 1.55);
	ROUGHNESS = 0.43;
}
