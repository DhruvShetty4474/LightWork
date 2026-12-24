shader_type spatial;
render_mode unshaded, fog_disabled;

uniform sampler2D feed : source_color, filter_nearest, hint_default_black;
uniform float brightness = 1.6;
uniform float noise_amount = 0.08;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec3 color = texture(feed, UV).rgb;
	float value = dot(color, vec3(0.299, 0.587, 0.114)) * brightness;
	value += (hash(floor(UV * vec2(320.0, 240.0)) + floor(TIME * 12.0)) - 0.5) * noise_amount;
	value *= 0.85 + 0.15 * sin(UV.y * 240.0 * PI);
	ALBEDO = max(value, 0.0) * vec3(0.75, 1.0, 0.8);
}
