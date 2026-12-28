shader_type canvas_item;

uniform vec4 rim_color : source_color = vec4(0.82, 0.65, 0.32, 1.0);
uniform float vignette : hint_range(0.0, 0.6) = 0.22;

void fragment() {
	vec2 uv = UV - vec2(0.5);
	float dist = length(uv);
	float edge = smoothstep(0.495, 0.468, dist);
	vec4 tex = texture(TEXTURE, UV);
	float vig = 1.0 - smoothstep(0.24, 0.50, dist) * vignette;
	float inner_rim = smoothstep(0.435, 0.468, dist) * smoothstep(0.50, 0.468, dist);
	vec3 rgb = mix(tex.rgb * vig, rim_color.rgb, inner_rim * 0.55);
	COLOR = vec4(rgb, tex.a * edge);
}
