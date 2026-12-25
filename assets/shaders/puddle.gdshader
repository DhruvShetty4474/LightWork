shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never;
// A flat puddle with an uneven edge.

uniform vec3 tint : source_color = vec3(0.09, 0.07, 0.05);

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 p = UV - 0.5;
	float angle = atan(p.y, p.x);
	float edge = 0.33 + 0.12 * noise(vec2(cos(angle), sin(angle)) * 2.2 + 7.0) + 0.03 * noise(p * 22.0);
	float inside = 1.0 - smoothstep(edge - 0.03, edge, length(p));
	ALBEDO = tint;
	ROUGHNESS = 0.04;
	SPECULAR = 0.9;
	NORMAL = normalize(NORMAL + vec3(noise(p * 9.0) - 0.5, 0.0, noise(p * 9.0 + 4.0) - 0.5) * 0.12);
	ALPHA = inside * 0.72;
}
