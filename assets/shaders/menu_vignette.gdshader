shader_type canvas_item;
void fragment() {
	float edge = smoothstep(0.25, 0.75, length((UV - vec2(0.5)) * vec2(1.08, 0.97)));
	COLOR = vec4(0.017,0.033,0.068,0.44 + edge * 0.49);
}
