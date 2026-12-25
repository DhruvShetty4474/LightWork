shader_type canvas_item;
render_mode unshaded;
// A little grain and darker corners. Drawn over the picture without reading it back, so it costs next to nothing.

uniform float grain : hint_range(0.0, 0.2) = 0.02;
uniform float vignette : hint_range(0.0, 1.0) = 0.34;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	float speck = hash(floor(FRAGCOORD.xy * 0.75) + fract(TIME * 7.13) * 91.0) - 0.5;
	vec2 off = UV - 0.5;
	float dark = smoothstep(0.32, 0.86, length(off * vec2(1.05, 0.95))) * vignette;
	float strength = abs(speck) * grain * 2.0;
	COLOR = vec4(vec3(step(0.0, speck) * strength / max(strength + dark, 0.0001)), clamp(strength + dark, 0.0, 1.0));
}
