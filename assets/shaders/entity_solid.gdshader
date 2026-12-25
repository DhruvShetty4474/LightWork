shader_type spatial;
render_mode diffuse_lambert, specular_disabled;

#include "res://assets/shaders/entity_common.gdshaderinc"

void vertex() {
	local_position = vec3(UV, 0.0);
	POSITION = snap(PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
}

void fragment() {
	vec3 colour = surface(COLOR.rgb);
	float noise = tv_static(FRAGCOORD.xy, TIME);
	ALBEDO = mix(colour, vec3(noise), static_amount);
	EMISSION = colour * (glow + 0.03) + vec3(noise * noise) * static_amount * 0.8;
}
