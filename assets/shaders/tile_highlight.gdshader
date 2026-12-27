shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
void fragment(){
	float edge = max(abs(UV.x - 0.5), abs(UV.y - 0.5));
	float pulse = 0.48 + 0.16 * sin(TIME * 4.);
	ALBEDO = COLOR.rgb;
	ALPHA = (pulse + 0.45 * smoothstep(0.36,0.405,edge)) * (1.0-smoothstep(0.46,0.5,edge));
}
