// Shared by the solid and see-through entity shaders. Colour is painted per vertex in Blender.

uniform vec4 tint : source_color = vec4(1.0);
uniform float glow = 0.0;
// 0 is flesh, 1 is pure television static.
uniform float static_amount : hint_range(0.0, 1.0) = 0.0;
uniform vec2 snap_resolution = vec2(320.0, 180.0);
// Grain cells per metre, standing in for a low-res texture.
uniform float grain_scale = 90.0;
// Lifts the painted colours, which already carry their own shading, out of the murk.
uniform float brightness = 2.4;

// Where the vertex rests, stored in the UVs, so the grain stays put on moving skin.
varying vec3 local_position;

float hash(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

vec4 snap(vec4 clip) {
	if (clip.w > 0.0) {
		vec2 half_res = snap_resolution * 0.5;
		clip.xy = round(clip.xy / clip.w * half_res) / half_res * clip.w;
	}
	return clip;
}

vec3 surface(vec3 painted) {
	return min(painted * brightness, vec3(1.0)) * tint.rgb * mix(0.85, 1.08, hash(floor(local_position * grain_scale)));
}

float tv_static(vec2 pixel, float time) {
	return hash(vec3(floor(pixel / 3.0), floor(mod(time, 60.0) * 24.0)));
}
