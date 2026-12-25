shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
// World-aligned square tiles, for shop floors and drop ceilings.

uniform vec3 tile_color : source_color = vec3(0.62, 0.64, 0.62);
uniform vec3 grout_color : source_color = vec3(0.36, 0.38, 0.38);
uniform float tile_size = 0.5;
uniform float grout = 0.04;

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 cell = world_pos.xz / tile_size;
	vec2 edge = step(fract(cell), vec2(grout));
	float shade = 0.94 + 0.06 * fract(sin(dot(floor(cell), vec2(12.98, 78.23))) * 437.5);
	ALBEDO = mix(tile_color * shade, grout_color, max(edge.x, edge.y));
}
