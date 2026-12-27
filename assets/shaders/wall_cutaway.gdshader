shader_type spatial;
render_mode cull_back;
void fragment(){
	float fade = smoothstep(0.25,0.55,-INV_VIEW_MATRIX[2].z);
	float noise = fract(52.982 * fract(dot(FRAGCOORD.xy, vec2(0.06711,0.00584))));
	if (noise < fade * 0.92) { discard; }
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.61;
}
