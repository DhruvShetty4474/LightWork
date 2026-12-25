shader_type sky;
// Moonlit clouds over a countryside town, with stars and a moon where the first DirectionalLight3D shines
// from. Towards the end of the shift the sun starts to come up.

/** Two tileable layers of cloud, in red and green. */
uniform sampler2D clouds : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform vec3 zenith : source_color = vec3(0.045, 0.055, 0.14);
uniform vec3 middle : source_color = vec3(0.13, 0.115, 0.23);
uniform vec3 town_glow : source_color = vec3(0.88, 0.58, 0.4);
uniform vec3 moon_color : source_color = vec3(0.93, 0.94, 0.9);
uniform vec3 dawn_low : source_color = vec3(1.0, 0.46, 0.16);
uniform vec3 dawn_high : source_color = vec3(0.4, 0.26, 0.5);
/** 0 is the middle of the night. 1 is six in the morning. */
uniform float dawn : hint_range(0.0, 1.0) = 0.0;
/** 0 is clear. 1 hides the stars. */
uniform float cover : hint_range(0.0, 1.0) = 0.5;
uniform float drift = 0.0;
uniform float moon_radius = 0.036;
uniform vec3 sunrise = vec3(-0.45, 0.0, 0.9);

float hash(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

void sky() {
	float height = max(EYEDIR.y, 0.0);
	float towards = dot(normalize(EYEDIR.xz + 0.0001), normalize(sunrise.xz)) * 0.5 + 0.5;
	vec3 color = mix(middle, zenith, smoothstep(0.0, 0.55, height));
	// The glow of towns behind the hills, warmer on one side.
	float low = exp(-height * 7.0);
	color += town_glow * low * mix(0.16, 0.5, towards * towards);
	vec3 morning = mix(dawn_low * mix(0.45, 1.25, towards * towards), dawn_high, smoothstep(0.0, 0.42, height));
	color = mix(color, morning * 0.8, dawn * mix(0.55, 1.0, exp(-height * 2.2)));

	vec3 light = moon_color * 0.1;
	float halo = 0.0;
	float disc = 0.0;
	vec3 face = vec3(0.0);
	if (LIGHT0_ENABLED && dot(EYEDIR, LIGHT0_DIRECTION) > 0.0) {
		vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), LIGHT0_DIRECTION));
		vec3 up = cross(LIGHT0_DIRECTION, right);
		vec2 uv = vec2(dot(EYEDIR, right), dot(EYEDIR, up)) / moon_radius;
		float dist = length(uv);
		halo = exp(-dist * 0.14);
		disc = 1.0 - smoothstep(0.96, 1.02, dist);
		vec2 sea = uv * 0.09 + 0.31;
		float seas = smoothstep(0.42, 0.66, texture(clouds, sea).g);
		face = moon_color * (1.0 - seas * 0.42) * (1.0 - 0.25 * dist * dist) * 1.5;
	}
	float stars = 0.0;
	if (!AT_CUBEMAP_PASS && height > 0.02) {
		vec3 cell = EYEDIR * 190.0;
		vec3 id = floor(cell);
		float seed = hash(id);
		vec3 off = fract(cell) - 0.5;
		stars = step(0.991, seed) * smoothstep(0.3, 0.0, length(off)) * (0.4 + 1.6 * fract(seed * 731.0));
		stars *= smoothstep(0.03, 0.3, height) * (1.0 - dawn);
	}
	color += stars * vec3(0.8, 0.88, 1.0);
	color += moon_color * halo * 0.16 * (1.0 - dawn * 0.7);
	color = mix(color, face, disc * (1.0 - dawn * 0.6));

	if (EYEDIR.y > 0.004) {
		// A flat layer of cloud, seen from below.
		vec2 plane = EYEDIR.xz / (EYEDIR.y + 0.12);
		vec2 wind = vec2(drift, drift * 0.4);
		float broad = texture(clouds, plane * 0.085 + wind).r;
		float fine = texture(clouds, plane * 0.27 + wind * 1.7).g;
		float body = broad * 0.72 + fine * 0.34;
		float edge = mix(0.62, 0.3, cover);
		float thick = smoothstep(edge, edge + 0.32, body);
		float thin = smoothstep(edge - 0.06, edge + 0.1, body);
		vec3 under = mix(zenith * 1.5, middle * 0.75, 0.5) + town_glow * exp(-height * 3.6) * mix(0.1, 0.42, towards);
		under = mix(under, mix(dawn_low * mix(0.5, 1.5, towards), dawn_high * 0.75, smoothstep(0.02, 0.38, height)), dawn * 0.85);
		// Edges catch the moon, the middle stays dark.
		vec3 lined = under + (light * 0.5 + moon_color * halo * 0.65) * (1.0 - thick * 0.8) * (1.0 - dawn * 0.6);
		color = mix(color, lined * mix(1.15, 0.6, thick), thin * smoothstep(0.004, 0.09, EYEDIR.y) * 0.94);
	}
	// Below the horizon, for the parts of reflections that miss the ground.
	color = mix(color, middle * 0.18 + town_glow * 0.04, smoothstep(0.0, -0.05, EYEDIR.y));
	COLOR = color;
}
