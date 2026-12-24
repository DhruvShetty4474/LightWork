shader_type canvas_item;
// Full-screen pixelation, ordered dithering and colour reduction.

uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform float color_steps = 32.0;
uniform float pixel_size = 2.0;

const float BAYER[16] = float[](
	0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0,
	3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0
);

void fragment() {
	vec2 cell = floor(FRAGCOORD.xy / pixel_size);
	vec3 color = texture(screen, (cell + 0.5) * pixel_size * SCREEN_PIXEL_SIZE).rgb;
	ivec2 p = ivec2(cell) % 4;
	float threshold = (BAYER[p.y * 4 + p.x] + 0.5) / 16.0;
	COLOR = vec4(floor(color * color_steps + threshold) / color_steps, 1.0);
}
