shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// Streaks that wrap around the camera, and stop at the roofs.

uniform float amount : hint_range(0.0, 1.0) = 1.0;
uniform vec3 box = vec3(22.0, 9.0, 22.0);
uniform float fall_speed = 11.0;
/** Ground rectangles that stay dry: x0, z0, x1, z1. */
uniform vec4 roof_a = vec4(-10.4, -12.3, 10.4, 0.8);
uniform vec4 roof_b = vec4(-11.0, 6.0, 3.0, 15.0);
uniform vec2 roof_heights = vec2(3.7, 5.4);

varying float shown;

bool under(vec3 p, vec4 roof, float height) {
	return p.y < height && p.x > roof.x && p.x < roof.z && p.z > roof.y && p.z < roof.w;
}

void vertex() {
	vec3 seed = MODEL_MATRIX[3].xyz;
	vec3 cam = CAMERA_POSITION_WORLD;
	vec3 p = seed;
	p.y -= TIME * fall_speed * (0.85 + 0.3 * fract(seed.x * 7.1));
	p = mod(p - cam, box) + cam - box * vec3(0.5, 0.35, 0.5);
	shown = fract(seed.z * 13.7) < amount ? 1.0 : 0.0;
	if (p.y < -0.12 || under(p, roof_a, roof_heights.x) || under(p, roof_b, roof_heights.y)) {
		shown = 0.0;
	}
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cam - p));
	vec3 world = p + (side * VERTEX.x + vec3(0.02, 1.0, 0.0) * VERTEX.y) * shown;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
}

void fragment() {
	ALBEDO = vec3(0.55, 0.62, 0.72);
	ALPHA = shown * 0.2 * (1.0 - abs(UV.y - 0.5) * 2.0);
}
