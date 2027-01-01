shader_type canvas_item;

void fragment() {
	float edge = smoothstep(0.12, 0.68, length(UV - vec2(0.5)));
	COLOR.a *= mix(0.33, 0.94, edge);
}
