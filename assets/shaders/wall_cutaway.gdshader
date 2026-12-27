shader_type spatial;
render_mode cull_back;
varying flat float fade;
void vertex() {
	// As fachadas traseiras têm normal +Z. Use a câmera principal também no passe de sombras.
	fade = smoothstep(0.35, 0.60, -MAIN_CAM_INV_VIEW_MATRIX[2].z);
}
void fragment() {
	if (fade > 0.0) {
		float noise = fract(52.982 * fract(dot(FRAGCOORD.xy, vec2(0.06711, 0.00584))));
		if (noise < fade * 0.92) { discard; }
	}
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.61;
}
