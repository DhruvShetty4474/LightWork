// Shared by the solid and see-through entity shaders. Colour is painted per vertex in Blender;
// pores, veins, weave and wetness are added here, so that no body needs textures.

uniform vec4 tint : source_color = vec4(1.0);
uniform float glow = 0.0;
// 0 is flesh, 1 is pure television static.
uniform float static_amount : hint_range(0.0, 1.0) = 0.0;
// Strength of the pale hairs drawn hanging down the body. 0 is bare skin.
uniform float strands = 0.0;
// Lifts the painted colours, which already carry their own shading, out of the murk.
uniform float brightness = 2.0;
// How dull the surface is, how wet it can get in patches, and how deep its pores or threads are.
uniform float roughness : hint_range(0.0, 1.0) = 0.62;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
uniform float relief : hint_range(0.0, 2.0) = 0.5;
// Bumps per metre.
uniform float grain_scale = 420.0;
// Threads instead of pores.
uniform float weave : hint_range(0.0, 1.0) = 0.0;

// Where the vertex rests, stored in the UVs, so the detail stays put on moving skin.
varying vec3 local_position;

float hash(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float soft_noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash(vec3(cell, 1.0)), hash(vec3(cell + vec2(1.0, 0.0), 1.0)), f.x),
		mix(hash(vec3(cell + vec2(0.0, 1.0), 1.0)), hash(vec3(cell + vec2(1.0, 1.0), 1.0)), f.x),
		f.y
	);
}

// How proud the surface stands, in millimetres or so.
float bumps(vec2 at) {
	float pores = soft_noise(at * grain_scale) * 0.6 + soft_noise(at * grain_scale * 0.31) * 0.9;
	float veins = 1.0 - smoothstep(0.0, 0.09, abs(soft_noise(at * vec2(26.0, 11.0)) - 0.5));
	float threads = sin(at.x * grain_scale * 3.0) * sin(at.y * grain_scale * 3.0) + soft_noise(at * vec2(24.0, 7.0)) * 2.2;
	return mix(pores + veins * 0.8, threads, weave);
}

// Fine detail would only shimmer from far away.
float detail_fade(float distance_to_eye) {
	return 1.0 - smoothstep(2.0, 7.0, distance_to_eye);
}

vec3 bumped(vec3 normal, vec3 position, float strength) {
	float height = bumps(local_position.xy) * 0.0011 * strength;
	vec3 across = dFdx(position);
	vec3 along = dFdy(position);
	vec3 r1 = cross(along, normal);
	vec3 r2 = cross(normal, across);
	float area = dot(across, r1);
	vec3 slope = sign(area) * (dFdx(height) * r1 + dFdy(height) * r2);
	return normalize(abs(area) * normal - slope);
}

float wet_patches() {
	return wetness * smoothstep(0.35, 0.75, soft_noise(local_position.xy * vec2(9.0, 5.0)));
}

vec3 surface(vec3 painted) {
	float mottle = soft_noise(local_position.xy * 60.0) * 0.6 + soft_noise(local_position.xy * 240.0) * 0.4;
	vec3 colour = min(painted * brightness, vec3(1.0)) * tint.rgb * mix(0.8, 1.12, mottle) * mix(1.0, 0.72, wet_patches());
	if (strands > 0.0) {
		vec2 hair = local_position.xy * vec2(210.0, 24.0);
		hair.y += hash(vec3(floor(hair.x), 7.0, 3.0)) * 9.0;
		// Each hair fades out towards its tip.
		colour += vec3(0.3, 0.28, 0.26) * strands * step(0.62, hash(vec3(floor(hair), 1.0))) * fract(hair.y);
	}
	return colour;
}

float tv_static(vec2 pixel, float time) {
	return hash(vec3(floor(pixel / 3.0), floor(mod(time, 60.0) * 24.0)));
}
