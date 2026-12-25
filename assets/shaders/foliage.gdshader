shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Leaves, needles and blades of grass cut out of a picture, moving a little in the wind.

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint : source_color = vec3(1.0);
/** Metres that something one metre above its root moves. */
uniform float sway = 0.035;

void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	float phase = TIME * 1.3 + root.x * 0.35 + root.z * 0.27;
	float reach = min(max(VERTEX.y, 0.0), 4.0) * sway;
	VERTEX.x += (sin(phase) + 0.45 * sin(phase * 2.7 + VERTEX.y * 2.0)) * reach;
	VERTEX.z += cos(phase * 0.8 + VERTEX.x) * reach * 0.6;
}

void fragment() {
	vec4 leaf = texture(albedo_tex, UV);
	ALBEDO = leaf.rgb * tint * COLOR.rgb;
	ALPHA = leaf.a;
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ROUGHNESS = 0.8;
	SPECULAR = 0.3;
	BACKLIGHT = vec3(0.1, 0.12, 0.07);
}
