shader_type canvas_item;

uniform vec4 rim_color : source_color = vec4(0.85, 0.68, 0.34, 1.0);
uniform vec4 uv_rect = vec4(0.0, 0.0, 1.0, 1.0);
uniform float vignette : hint_range(0.0, 0.6) = 0.16;

void fragment() {
	// Normalize UV to [0..1] whether backed by a full texture or an AtlasTexture.
	vec2 local_uv = (UV - uv_rect.xy) / max(uv_rect.zw, vec2(0.0001));
	vec2 centered = local_uv - vec2(0.5);
	float dist = length(centered);
	float aa = max(fwidth(dist) * 1.15, 0.010);
	float edge = smoothstep(0.495 + aa * 0.5, 0.495 - aa * 0.5, dist);
	vec4 tex = texture(TEXTURE, UV);
	float vig = 1.0 - smoothstep(0.28, 0.50, dist) * vignette;
	float inner_rim = smoothstep(0.455, 0.492, dist) * edge;
	vec3 rgb = mix(tex.rgb * vig, rim_color.rgb, inner_rim * 0.48);
	COLOR = vec4(rgb, tex.a * edge);
}
