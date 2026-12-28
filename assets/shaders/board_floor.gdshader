shader_type spatial;

uniform sampler2D grain : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 size;
uniform bool parquet;
uniform vec3 dark : source_color;
uniform vec3 light : source_color;
uniform vec3 brass : source_color = vec3(0.77, 0.52, 0.25);

void fragment() {
	vec2 p = (UV - 0.5) * size;
	vec2 edge = size * 0.5 - abs(p);
	float d = min(edge.x, edge.y);
	vec2 q = vec2(p.x + p.y, p.y - p.x) * 1.27;
	vec2 cell = floor(q);
	vec3 color;
	if (parquet) {
		vec2 block = fract(q);
		if (mod(cell.x + cell.y, 2.0) < 1.0) { block = block.yx; }
		vec2 sample_uv = block * vec2(0.41, 0.23) + cell * vec2(0.33, 0.27);
		color = textureGrad(grain, sample_uv, dFdx(q) * 0.32, dFdy(q) * 0.32).rgb * 2.15;
		color *= 0.72 + 0.28 * smoothstep(0.0, 0.12, fract(block.x * 4.0));
	} else {
		color = mix(dark, light, mod(cell.x + cell.y, 2.0));
		color *= texture(grain, p / 4.0).rgb * 1.36;
	}
	float aa = max(0.004, fwidth(d) * 0.5);
	float line = abs(abs(d - 0.34) - 0.061);
	color = mix(color, brass, 1.0 - smoothstep(0.018 - aa, 0.018 + aa, line));
	ALBEDO = color * (0.53 + 0.47 * smoothstep(0.12, 0.74, d));
	ROUGHNESS = 0.56;
	SPECULAR = 0.16;
}
