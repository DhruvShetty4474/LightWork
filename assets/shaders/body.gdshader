shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Skin, cloth and bone, painted by tools/bodies.

uniform sampler2D albedo_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
// Red: shade in the folds. Green: roughness. Blue: how much light the flesh lets through.
uniform sampler2D surface_map : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;

// The vertex colours say which parts take a colour: red the top, green the trousers, blue the hair. Alpha marks the eyes.
uniform vec3 top_tint : source_color = vec3(1.0);
uniform vec3 bottom_tint : source_color = vec3(1.0);
uniform vec3 hair_tint : source_color = vec3(1.0);
uniform float glow = 0.0;
// 0 is flesh, 1 is pure television static.
uniform float static_amount : hint_range(0.0, 1.0) = 0.0;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
// A ghost has no feet: below this height it breaks up, and is gone at the floor.
uniform float fade_height = 0.0;
uniform float presence : hint_range(0.0, 1.0) = 1.0;

// Cloth that takes a colour is painted this grey.
const float CLOTH_GREY = 0.342;

varying float above_floor;
varying vec3 place;

float tv_static(vec2 pixel, float time) {
	vec3 p = fract(vec3(floor(pixel / 3.0), floor(mod(time, 60.0) * 24.0)) * 0.3183099 + 0.1) * 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

void vertex() {
	above_floor = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y - MODEL_MATRIX[3].y;
	place = VERTEX;
}

void fragment() {
	if (fade_height > 0.0 || presence < 1.0) {
		// The grain moves every frame, which the eye takes for something you can see through.
		vec2 pixel = FRAGCOORD.xy + 5.588238 * floor(mod(TIME * 60.0, 64.0));
		float grain = fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));
		float solid = 1.0;
		if (fade_height > 0.0) {
			// Frays into wisps that drift about.
			float wisp = sin(place.x * 21.0 + place.y * 13.0 + TIME * 0.7) * sin(place.z * 18.0 - place.y * 9.0 - TIME * 0.5);
			solid = smoothstep(0.03, 1.0, above_floor / fade_height + wisp * 0.22);
		}
		if (solid * presence <= grain) {
			discard;
		}
	}
	vec3 surface = texture(surface_map, UV).rgb;
	vec3 colour = texture(albedo_map, UV).rgb;
	colour *= mix(vec3(1.0), top_tint / CLOTH_GREY, COLOR.r);
	colour *= mix(vec3(1.0), bottom_tint / CLOTH_GREY, COLOR.g);
	colour *= mix(vec3(1.0), hair_tint * 3.3, COLOR.b);
	colour = min(colour, vec3(1.0));
	ALBEDO = colour * mix(1.0, 0.78, wetness);
	NORMAL_MAP = texture(normal_map, UV).rgb;
	AO = surface.r;
	AO_LIGHT_AFFECT = 0.4;
	ROUGHNESS = mix(surface.g, 0.22, wetness * (1.0 - COLOR.a));
	SPECULAR = mix(0.42, 0.12, COLOR.b);
	// Blood warms the edge of the shadow.
	BACKLIGHT = colour * vec3(0.5, 0.13, 0.07) * surface.b * 0.4;
	SSS_STRENGTH = surface.b * 0.22;
	EMISSION = vec3(0.0);
	if (glow > 0.0) {
		// Bright enough to wash out the pupils.
		ALBEDO = mix(ALBEDO, vec3(0.8, 0.85, 0.9), COLOR.a);
		EMISSION += ALBEDO * glow * COLOR.a;
	}
	if (static_amount > 0.0) {
		float noise = tv_static(FRAGCOORD.xy, TIME);
		ALBEDO = mix(ALBEDO, vec3(noise), static_amount);
		EMISSION += vec3(noise * noise) * static_amount * 0.8;
	}
}
