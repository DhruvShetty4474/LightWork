shader_type sky;
// Night sky with stars and a moon that sits where the first DirectionalLight3D shines from.

uniform vec3 horizon_color : source_color = vec3(0.12, 0.16, 0.24);
uniform vec3 ground_color : source_color = vec3(0.04, 0.056, 0.09);
uniform vec3 zenith_color : source_color = vec3(0.06, 0.08, 0.15);
uniform vec3 moon_color : source_color = vec3(0.93, 0.94, 0.86);
uniform float moon_radius = 0.055;
uniform float star_amount : hint_range(0.0, 0.05) = 0.005;

float hash(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

void sky() {
	vec3 color = mix(horizon_color, zenith_color, smoothstep(0.0, 0.6, EYEDIR.y));
	color = mix(ground_color, color, smoothstep(0.0, 0.12, EYEDIR.y));
	vec3 cell = floor(EYEDIR * 260.0);
	float star = step(1.0 - star_amount, hash(cell)) * hash(cell + 7.0);
	color += star * smoothstep(0.08, 0.4, EYEDIR.y) * 0.6;
	if (LIGHT0_ENABLED) {
		vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), LIGHT0_DIRECTION));
		vec3 up = cross(LIGHT0_DIRECTION, right);
		vec2 uv = vec2(dot(EYEDIR, right), dot(EYEDIR, up)) / moon_radius;
		if (dot(EYEDIR, LIGHT0_DIRECTION) > 0.0) {
			float dist = length(uv);
			color += moon_color * 0.22 * exp(-dist * 0.45);
			if (dist < 1.0) {
				float crater = 1.0;
				crater -= 0.22 * (1.0 - smoothstep(0.25, 0.4, length(uv - vec2(-0.3, 0.25))));
				crater -= 0.18 * (1.0 - smoothstep(0.18, 0.3, length(uv - vec2(0.35, 0.1))));
				crater -= 0.2 * (1.0 - smoothstep(0.2, 0.34, length(uv - vec2(0.0, -0.45))));
				color = moon_color * crater;
			}
		}
	}
	COLOR = color;
}
