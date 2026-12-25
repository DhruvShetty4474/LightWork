shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, depth_prepass_alpha;
// See-through in the middle, denser at the edges, gone at the feet.

#include "res://assets/shaders/entity_common.gdshaderinc"

uniform float alpha : hint_range(0.0, 1.0) = 0.6;

varying float height_above_floor;

void vertex() {
	local_position = vec3(UV, 0.0);
	height_above_floor = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;
}

void fragment() {
	vec3 colour = surface(COLOR.rgb);
	float rim = 1.0 - abs(dot(normalize(NORMAL), normalize(VIEW)));
	NORMAL = bumped(NORMAL, VERTEX, relief * detail_fade(-VERTEX.z));
	ALBEDO = colour;
	ROUGHNESS = mix(roughness, 0.16, wet_patches());
	EMISSION = colour * (glow + 0.1 + rim * 0.25);
	ALPHA = clamp(alpha * mix(0.75, 1.3, rim) * smoothstep(-0.05, 0.35, height_above_floor) + glow, 0.0, 1.0);
}
