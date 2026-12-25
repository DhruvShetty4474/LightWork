class_name GraphicsOptions
extends RefCounted
## Every graphics option: its name in the menu, its choices, and what each preset picks.

const PRESETS: Array[String] = ["Low", "Medium", "High", "Ultra"]
const CUSTOM: int = 4

## Choices are stored by their position. Options without "presets" belong to the screen, not to a preset.
## "advanced" ones do nothing in the Basic renderer.
const CHOICES: Dictionary[StringName, Dictionary] = {
	&"window": {"title": "Display mode", "choices": ["Window", "Borderless full screen", "Full screen"], "value": 0},
	&"size": {"title": "Window size", "choices": ["1280 x 720", "1600 x 900", "1920 x 1080", "2560 x 1440"], "value": 0},
	&"vsync": {"title": "V-sync", "choices": ["Off", "On", "Adaptive"], "value": 1},
	&"fps": {"title": "Frame rate limit", "choices": ["30", "60", "90", "120", "144", "None"], "value": 5},
	&"smart": {"title": "Lower resolution to stay smooth", "choices": ["Off", "On"], "value": 1},
	&"upscale": {"title": "Upscaling", "choices": ["Plain", "FSR 1", "FSR 2"], "presets": [1, 1, 1, 0], "advanced": true},
	&"aa": {"title": "Smooth edges", "choices": ["Off", "FXAA", "SMAA", "MSAA 2x", "MSAA 4x", "TAA"], "presets": [1, 2, 2, 3]},
	&"shadows": {"title": "Shadows", "choices": ["Off", "Low", "Medium", "High", "Ultra"], "presets": [1, 2, 3, 4]},
	&"occlusion": {"title": "Contact shadows (SSAO)", "choices": ["Off", "Low", "High"], "presets": [0, 1, 1, 2], "advanced": true},
	&"reflections": {"title": "Reflections", "choices": ["Off", "Simple", "Screen-space", "Screen-space, fine"], "presets": [1, 1, 2, 3], "advanced": true},
	&"mist": {"title": "Light in the mist", "choices": ["Off", "Low", "High"], "presets": [0, 1, 1, 2], "advanced": true},
	&"glow": {"title": "Glow", "choices": ["Off", "On"], "presets": [0, 1, 1, 1]},
	&"textures": {"title": "Texture detail", "choices": ["Low", "Medium", "High", "Ultra"], "presets": [0, 1, 2, 3]},
	&"plants": {"title": "Grass and bushes", "choices": ["Few", "Some", "Many", "All"], "presets": [0, 1, 2, 3]},
	&"distance": {"title": "View distance", "choices": ["Short", "Medium", "Far"], "presets": [0, 1, 2, 2]},
	&"cctv": {"title": "Security camera picture", "choices": ["Low", "Medium", "High"], "presets": [0, 1, 2, 2]},
	&"film": {"title": "Film grain", "choices": ["Off", "On"], "presets": [0, 1, 1, 1]},
}
## Share of the window's resolution that each preset draws the world at.
const SCALES: Array[float] = [0.6, 0.75, 0.85, 1.0]
const SIZES: Array[Vector2i] = [Vector2i(1280, 720), Vector2i(1600, 900), Vector2i(1920, 1080), Vector2i(2560, 1440)]
const FRAME_LIMITS: Array[int] = [30, 60, 90, 120, 144, 0]


static func get_preset(level: int) -> Dictionary[StringName, int]:
	var values: Dictionary[StringName, int] = {}
	for key: StringName in CHOICES:
		if CHOICES[key].has("presets"):
			values[key] = (CHOICES[key]["presets"] as Array)[level] as int
	return values


## A fair first guess. GraphicsQuality measures the real speed and corrects it.
static func guess_preset() -> int:
	match RenderingServer.get_video_adapter_type():
		RenderingDevice.DEVICE_TYPE_DISCRETE_GPU:
			return 2
		RenderingDevice.DEVICE_TYPE_INTEGRATED_GPU, RenderingDevice.DEVICE_TYPE_CPU:
			return 0
	return 1


## False when running on OpenGL, either by choice or because the graphics card has no Vulkan.
static func is_advanced() -> bool:
	return RenderingServer.get_current_rendering_method() != "gl_compatibility"


## Whatever belongs to the window rather than to the scene.
static func apply_to_window(window: Window, values: Dictionary[StringName, int], scale: float) -> void:
	var limit: int = FRAME_LIMITS[values[&"fps"]]
	Engine.max_fps = limit
	if DisplayServer.get_name() != "headless" and not window.unfocusable:
		var modes: Array[Window.Mode] = [Window.MODE_WINDOWED, Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]
		if window.mode != modes[values[&"window"]] and not (values[&"window"] == 0 and window.mode == Window.MODE_MAXIMIZED):
			window.mode = modes[values[&"window"]]
		var syncs: Array[DisplayServer.VSyncMode] = [
			DisplayServer.VSYNC_DISABLED, DisplayServer.VSYNC_ENABLED, DisplayServer.VSYNC_ADAPTIVE
		]
		if DisplayServer.window_get_vsync_mode() != syncs[values[&"vsync"]]:
			DisplayServer.window_set_vsync_mode(syncs[values[&"vsync"]])
	var advanced: bool = is_advanced()
	var upscalers: Array[Viewport.Scaling3DMode] = [
		Viewport.SCALING_3D_MODE_BILINEAR, Viewport.SCALING_3D_MODE_FSR, Viewport.SCALING_3D_MODE_FSR2
	]
	window.scaling_3d_mode = upscalers[values[&"upscale"]] if advanced else Viewport.SCALING_3D_MODE_BILINEAR
	window.scaling_3d_scale = scale
	var smooth: int = values[&"aa"]
	window.screen_space_aa = (
		Viewport.SCREEN_SPACE_AA_FXAA if smooth == 1 else
		Viewport.SCREEN_SPACE_AA_SMAA if smooth == 2 else Viewport.SCREEN_SPACE_AA_DISABLED
	)
	window.msaa_3d = Viewport.MSAA_2X if smooth == 3 else Viewport.MSAA_4X if smooth == 4 else Viewport.MSAA_DISABLED
	# FSR 2 smooths edges over time by itself.
	window.use_taa = advanced and smooth == 5 and values[&"upscale"] != 2
	var detail: int = values[&"textures"]
	window.anisotropic_filtering_level = [
		Viewport.ANISOTROPY_2X, Viewport.ANISOTROPY_4X, Viewport.ANISOTROPY_8X, Viewport.ANISOTROPY_16X
	][detail] as Viewport.AnisotropicFiltering
	window.texture_mipmap_bias = [1.2, 0.4, 0.0, -0.3][detail] as float
	window.mesh_lod_threshold = [4.0, 2.0, 1.0][values[&"distance"]] as float
	var shadows: int = values[&"shadows"]
	window.positional_shadow_atlas_size = [0, 1024, 2048, 4096, 4096][shadows] as int
	RenderingServer.directional_shadow_atlas_set_size([1024, 1024, 2048, 4096, 4096][shadows] as int, true)
	var filters: Array[RenderingServer.ShadowQuality] = [
		RenderingServer.SHADOW_QUALITY_HARD, RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_HIGH
	]
	RenderingServer.positional_soft_shadow_filter_set_quality(filters[shadows])
	RenderingServer.directional_soft_shadow_filter_set_quality(filters[shadows])
	if advanced:
		RenderingServer.environment_set_ssao_quality(
			RenderingServer.ENV_SSAO_QUALITY_MEDIUM if values[&"occlusion"] == 2 else RenderingServer.ENV_SSAO_QUALITY_LOW,
			values[&"occlusion"] != 2, 0.5, 2, 30.0, 60.0
		)
		RenderingServer.environment_set_volumetric_fog_volume_size(96 if values[&"mist"] == 2 else 64, 96 if values[&"mist"] == 2 else 48)
