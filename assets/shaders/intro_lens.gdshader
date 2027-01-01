shader_type canvas_item;

// Aplica a vinheta à imagem do palco sem escurecer a placa nem os controles.
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float edge = smoothstep(0.28, 1.85, dot(p, p));
	COLOR.rgb = mix(COLOR.rgb, vec3(0.059, 0.027, 0.016), 0.44 * edge);
}
