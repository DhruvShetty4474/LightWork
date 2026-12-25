shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

#include "res://assets/shaders/entity_common.gdshaderinc"

void vertex() {
	local_position = vec3(UV, 0.0);
}

void fragment() {
	vec3 colour = surface(COLOR.rgb);
	float near = detail_fade(-VERTEX.z);
	if (near > 0.0 && relief > 0.0) {
		NORMAL = bumped(NORMAL, VERTEX, relief * near);
	}
	float noise = static_amount > 0.0 ? tv_static(FRAGCOORD.xy, TIME) : 0.0;
	ALBEDO = mix(colour, vec3(noise), static_amount);
	ROUGHNESS = mix(roughness, 0.16, wet_patches());
	SPECULAR = 0.45;
	EMISSION = colour * (glow + 0.012) + vec3(noise * noise) * static_amount * 0.8;
}
