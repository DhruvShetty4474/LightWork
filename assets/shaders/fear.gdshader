shader_type canvas_item;
// The edges of sight closing in.

uniform float strength : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	float edge = length((UV - 0.5) * vec2(1.25, 1.1));
	float pulse = 1.0 + 0.06 * sin(TIME * 7.0) * strength;
	float shade = smoothstep(0.75 - strength * 0.3, 0.95, edge * pulse);
	COLOR = vec4(0.02, 0.0, 0.0, shade * strength * 0.85);
}
