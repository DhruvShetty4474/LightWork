shader_type canvas_item;
// Old paper: mottling, blotches, ruled lines and a dark gutter at the spine.

uniform float page_seed = 1.0;
uniform float stain : hint_range(0.0, 1.0) = 1.0;
uniform float spine_side = 0.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7)) + page_seed) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
		mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float fbm(vec2 p) {
	return noise(p) * 0.5 + noise(p * 2.1) * 0.3 + noise(p * 4.7) * 0.2;
}

void fragment() {
	vec3 color = vec3(0.8, 0.73, 0.57) * mix(1.0, 0.82, stain);
	color *= 0.85 + 0.2 * fbm(UV * 6.0);
	float blotch = smoothstep(0.6, 0.78, fbm(UV * 2.5 + 11.0));
	color = mix(color, vec3(0.32, 0.17, 0.1), blotch * 0.45 * stain);
	float line = smoothstep(0.94, 1.0, sin(UV.y * 110.0));
	color = mix(color, vec3(0.45, 0.45, 0.5), line * 0.18);
	vec2 edge = min(UV, 1.0 - UV);
	color *= mix(0.55, 1.0, smoothstep(0.0, 0.14, min(edge.x, edge.y) + 0.03 * noise(UV * 20.0)));
	color *= mix(0.45, 1.0, smoothstep(0.0, 0.16, abs(UV.x - spine_side)));
	COLOR = vec4(color, 1.0);
}
