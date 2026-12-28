shader_type spatial;

uniform sampler2D marble : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 bronze : source_color = vec3(0.51, 0.31, 0.13);
uniform vec3 slate : source_color = vec3(0.12, 0.19, 0.21);
varying vec2 local;
varying flat vec2 offset;

void vertex() {
	local = VERTEX.xz;
	// Sample inside one of the four staggered rows in the marble photograph.
	vec2 cell = floor(MODEL_MATRIX[3].xz);
	int row = int(mod(cell.y + 3.0 * cell.x, 4.0));
	vec2 centers[4] = vec2[4](vec2(0.18, 0.103), vec2(0.26, 0.326),
			vec2(0.47, 0.563), vec2(0.88, 0.833));
	offset = centers[row];
}

void fragment() {
	vec2 p = 0.5 - abs(local);
	float d = min(p.x, p.y);
	float diamond = p.x + p.y;
	float aa = max(fwidth(diamond) * 0.42, 0.002);
	vec3 stone = texture(marble, offset + local * 0.18).rgb * COLOR.rgb * vec3(1.14, 1.115, 1.08);
	stone *= 0.82 + 0.18 * smoothstep(0.0, 0.06, d);
	stone = mix(bronze, stone, smoothstep(0.156 - aa, 0.156 + aa, diamond));
	stone = mix(slate, stone, smoothstep(0.117 - aa, 0.117 + aa, diamond));
	ALBEDO = mix(bronze, stone, smoothstep(0.045 - aa, 0.045 + aa, diamond));
	ROUGHNESS = 0.61;
	SPECULAR = 0.19;
}
