shader_type spatial;
render_mode unshaded, cull_disabled;
uniform vec4 tint : source_color;
uniform float speed = 1.0;
void fragment() {
	vec2 p = UV - 0.5;
	float r = length(p);
	float t = TIME * speed;
	float ticks = step(0.0, cos(atan(p.y, p.x) * 14.0 + t * 2.0));
	float ring = 1.0 - smoothstep(0.02,0.035,abs(r - 0.41));
	float inner = 1.0 - smoothstep(0.01,0.02,abs(r - 0.33));
	ALBEDO = tint.rgb * (1.25 + 0.32 * sin(t * 2.0));
	ALPHA = max(ring + inner * ticks, 0.22 * (1.0 - smoothstep(0.3,0.5,r)));
}
