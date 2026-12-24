shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
// PS1-style vertex snapping. Use on props; large walls show seams.

uniform vec4 albedo : source_color = vec4(0.5, 0.5, 0.5, 1.0);
uniform vec2 snap_resolution = vec2(320.0, 180.0);

void vertex() {
	vec4 clip = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	if (clip.w > 0.0) {
		vec2 half_res = snap_resolution * 0.5;
		clip.xy = round(clip.xy / clip.w * half_res) / half_res * clip.w;
	}
	POSITION = clip;
}

void fragment() {
	ALBEDO = albedo.rgb;
}
