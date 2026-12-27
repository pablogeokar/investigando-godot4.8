shader_type spatial;
render_mode unshaded, cull_disabled, blend_add;
void fragment() {
	float h = 1.0 - UV.y;
	float x = (UV.x - 0.5) * 2.0 + 0.12 * h * sin(6.0 * TIME + h * 8.0);
	float flame = 0.9 - abs(x) - h + 0.12 * sin(x * 17.0 + TIME * 5.0 - h * 4.0);
	ALBEDO = mix(vec3(1.0,0.22,0.035),vec3(1.0,0.8,0.32),smoothstep(0.1,0.6,flame));
	ALPHA = smoothstep(-0.12,0.19,flame);
}
