shader_type spatial;
render_mode unshaded, fog_disabled;

uniform sampler2D feed : source_color, filter_nearest, hint_default_black;
uniform float brightness = 1.6;
uniform float noise_amount = 0.08;
// Left, top, right, bottom of whatever is moving, from 0 to 1. Empty when nothing is.
uniform vec4 motion_box = vec4(0.0);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec3 color = texture(feed, UV).rgb;
	float value = dot(color, vec3(0.299, 0.587, 0.114)) * brightness;
	value += (hash(floor(UV * vec2(320.0, 240.0)) + floor(TIME * 12.0)) - 0.5) * noise_amount;
	value *= 0.85 + 0.15 * sin(UV.y * 240.0 * PI);
	ALBEDO = max(value, 0.0) * vec3(0.75, 1.0, 0.8);
	vec2 inside = min(UV - motion_box.xy, motion_box.zw - UV);
	float edge = min(inside.x, inside.y);
	if (motion_box.z > motion_box.x && edge > 0.0 && edge < 0.006 && fract(TIME * 1.5) < 0.75) {
		ALBEDO = vec3(1.0, 0.25, 0.15);
	}
}
