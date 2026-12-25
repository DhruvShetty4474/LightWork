shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Strips of strands from tools/bodies/hair.py. All bodies share one picture.

uniform sampler2D strands : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 hair_tint : source_color = vec3(0.06, 0.05, 0.045);
// How far the tips drift by themselves, in metres.
uniform float sway = 0.006;
// Where loose hair is left behind as its owner moves, in the world.
uniform vec3 drift = vec3(0.0);
uniform float shine : hint_range(0.0, 1.0) = 0.4;
uniform float presence : hint_range(0.0, 1.0) = 1.0;

void vertex() {
	// Green: how loose this bit is, from 0 at the root to 1 at the end of very long hair.
	vec3 pull = drift + vec3(sin(TIME * 1.1 + VERTEX.y * 6.0 + VERTEX.z * 9.0), 0.0, cos(TIME * 0.9 + VERTEX.x * 8.0)) * sway;
	VERTEX += (pull * mat3(MODEL_MATRIX)) * COLOR.g;
}

void fragment() {
	vec4 strand = texture(strands, UV);
	if (presence < 1.0 && presence <= fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))))) {
		discard;
	}
	// Red: how much light reaches this strip. Blue: whether it takes the hair colour.
	vec3 colour = strand.rgb * COLOR.r * mix(vec3(0.6), hair_tint * 4.0, COLOR.b);
	ALBEDO = colour;
	ALPHA = strand.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	// The highlight runs across the strands and breaks up over them.
	NORMAL = normalize(NORMAL + BINORMAL * (strand.g - 0.45) * 0.5);
	ANISOTROPY = 0.6;
	ROUGHNESS = mix(0.72, 0.42, shine);
	// The scalp underneath and the strips on top have to match, so the shine stays low.
	SPECULAR = 0.12 + 0.2 * shine;
	AO = COLOR.r;
	AO_LIGHT_AFFECT = 0.5;
	BACKLIGHT = colour * 0.35;
}
