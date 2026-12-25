shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Asphalt and concrete that have been outside for years: cracked, stained, and never quite dry.
// Mapped by world position, so that pieces join up.

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
/** Metres covered by one repeat of the textures. */
uniform float repeat_metres = 3.0;
uniform float relief : hint_range(0.0, 2.0) = 1.0;
uniform float cracks : hint_range(0.0, 1.0) = 0.0;
uniform float stains : hint_range(0.0, 1.0) = 0.3;
/** Share of the ground that holds water on a dry night. */
uniform float puddles : hint_range(0.0, 1.0) = 0.3;
/** 0 is a dry night. 1 is pouring. Set by Atmosphere. */
uniform float wetness : hint_range(0.0, 1.0) = 0.0;

varying vec3 world;

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
		mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y
	);
}

float fbm(vec2 p) {
	return noise(p) * 0.55 + noise(p * 2.17 + 13.1) * 0.29 + noise(p * 4.6 + 31.7) * 0.16;
}

// Rings where drops land.
vec2 ripples(vec2 p) {
	vec2 slope = vec2(0.0);
	for (int layer = 0; layer < 2; layer++) {
		vec2 q = p * (3.1 + float(layer) * 1.7) + float(layer) * 9.0;
		vec2 cell = floor(q);
		float seed = hash(cell + float(layer) * 17.0);
		float age = fract(TIME * 1.3 + seed * 7.0);
		vec2 away = q - cell - 0.5 - (vec2(hash(cell + 3.0), hash(cell + 5.0)) - 0.5) * 0.5;
		float dist = length(away);
		float ring = sin((dist - age * 0.45) * 42.0) * smoothstep(0.09, 0.0, abs(dist - age * 0.45)) * (1.0 - age);
		slope += away / max(dist, 0.01) * ring;
	}
	return slope;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 at = world.xz;
	vec2 uv = at / repeat_metres;
	// A second, larger and turned copy hides the repeats.
	vec2 far_uv = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * uv * 0.31;
	float blend = smoothstep(0.35, 0.65, noise(at * 0.23));
	vec3 color = mix(texture(albedo_tex, uv).rgb, texture(albedo_tex, far_uv).rgb, blend * 0.7);
	vec2 bump = texture(normal_tex, uv).rg * 2.0 - 1.0;
	float rough = texture(rough_tex, uv).r;

	float broad = fbm(at * 0.21 + 4.0);
	color *= mix(0.78, 1.18, broad);
	float stain = smoothstep(0.6, 0.78, fbm(at * 0.62 + 20.0));
	color *= 1.0 - stain * stains * 0.65;

	vec2 bent = at * 0.42 + vec2(fbm(at * 1.3), fbm(at * 1.3 + 8.0)) * 0.9;
	float seam = abs(noise(bent) - 0.5) + abs(noise(at * 2.3 + 40.0) - 0.5) * 0.02;
	float crack = (1.0 - smoothstep(0.004, 0.016, seam)) * smoothstep(0.42, 0.6, noise(at * 0.31 + 11.0)) * cracks;
	color *= 1.0 - crack * 0.8;
	rough = max(rough, crack);

	float level = fbm(at * 0.33 + 60.0) * 0.8 + noise(at * 1.7) * 0.12 + noise(at * 7.0) * 0.03;
	float edge = mix(0.75, 0.42, clamp(puddles * 0.55 + wetness * 0.45, 0.0, 1.0));
	float damp = smoothstep(edge - 0.2, edge, level);
	damp = max(damp, wetness * 0.85) * step(0.001, puddles + wetness);
	float water = smoothstep(edge, edge + 0.035, level) * step(0.001, puddles + wetness);

	color *= mix(1.0, 0.55, damp);
	rough = mix(rough, rough * 0.42, damp);
	color *= mix(1.0, 0.45, water);
	rough = mix(rough, 0.025, water);
	bump *= relief * mix(1.0, 0.03, water);
	vec2 slope = bump;
	if (wetness > 0.5) {
		slope += ripples(at) * 0.16 * wetness * max(water, 0.25);
	} else {
		slope += (vec2(noise(at * 5.0 + TIME * 0.35), noise(at * 5.0 - TIME * 0.3)) - 0.5) * 0.012 * water;
	}
	ALBEDO = color * tint * COLOR.rgb;
	ROUGHNESS = clamp(rough, 0.02, 1.0);
	SPECULAR = mix(0.35, 0.6, damp);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(slope.x, 1.0, -slope.y)), 0.0)).xyz);
}
