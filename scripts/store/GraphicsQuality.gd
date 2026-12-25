class_name GraphicsQuality
extends Node
## Fits the scene to the player's graphics settings. On the first night it measures how fast the
## computer really is, and later lowers the resolution for a while whenever things get heavy.

const BUSY: float = 0.88
const IDLE: float = 0.62
const MIN_SCALE: float = 0.5
const SCALE_STEP: float = 0.1
## Seconds of a steady load before anything changes.
const PATIENCE: float = 1.2
const SETTLE_SECONDS: float = 6.0
const MEASURE_SECONDS: float = 2.5
const FAR: Array[float] = [130.0, 260.0, 420.0]
const CASTERS: Array[int] = [0, 1, 2, 4, 8]
const CCTV_SIZES: Array[Vector2i] = [Vector2i(320, 240), Vector2i(480, 360), Vector2i(640, 480)]

@export var environment: WorldEnvironment
@export var moon: DirectionalLight3D

var _cctv_environment: Environment
var _load: float = 0.0
var _pressure: float = 0.0
var _relief: float = 0.0
var _calibration: float = 0.0
var _mist_density: float = 0.0


func _ready() -> void:
	_mist_density = environment.environment.volumetric_fog_density
	# The cameras get a plainer picture. Theirs is grey and tiny anyway.
	_cctv_environment = environment.environment.duplicate() as Environment
	_cctv_environment.glow_enabled = false
	_cctv_environment.ambient_light_energy *= 1.8
	_cctv_environment.tonemap_exposure *= 1.25
	_cctv_environment.fog_density *= 0.5
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	_calibration = -SETTLE_SECONDS
	Settings.changed.connect(_apply)
	_apply.call_deferred()


func _process(delta: float) -> void:
	var viewport: RID = get_viewport().get_viewport_rid()
	var cost: float = RenderingServer.viewport_get_measured_render_time_gpu(viewport)
	if cost <= 0.0 or get_tree().paused:
		return
	_load = lerpf(_load, cost / _get_budget(), minf(delta * 4.0, 1.0))
	if not Settings.is_calibrated:
		_calibrate(delta)
	elif Settings.graphics[&"smart"] == 1:
		_adapt(delta)


## Milliseconds the graphics card may take for one frame.
func _get_budget() -> float:
	var rate: float = 60.0
	if Engine.max_fps > 0:
		rate = minf(rate, Engine.max_fps)
	return 1000.0 / rate


func _calibrate(delta: float) -> void:
	_calibration += delta
	if _calibration < MEASURE_SECONDS:
		return
	if _load > BUSY and Settings.preset > 0:
		Settings.set_preset(Settings.preset - 1)
		_calibration = -1.0
	else:
		Settings.is_calibrated = true
		Settings.save()


func _adapt(delta: float) -> void:
	_pressure = _pressure + delta if _load > BUSY else 0.0
	_relief = _relief + delta if _load < IDLE else 0.0
	var scale: float = get_viewport().scaling_3d_scale
	if _pressure > PATIENCE and scale > MIN_SCALE:
		get_viewport().scaling_3d_scale = maxf(scale - SCALE_STEP, MIN_SCALE)
		_pressure = 0.0
	elif _relief > PATIENCE * 4.0 and scale < Settings.render_scale:
		get_viewport().scaling_3d_scale = minf(scale + SCALE_STEP, Settings.render_scale)
		_relief = 0.0


func _apply() -> void:
	var values: Dictionary[StringName, int] = Settings.graphics
	var advanced: bool = GraphicsOptions.is_advanced()
	var world: Environment = environment.environment
	world.ssao_enabled = advanced and values[&"occlusion"] > 0
	world.ssr_enabled = advanced and values[&"reflections"] >= 2
	world.ssr_max_steps = 72 if values[&"reflections"] == 3 else 36
	RenderingServer.environment_set_ssr_half_size(values[&"reflections"] != 3)
	world.volumetric_fog_enabled = advanced and values[&"mist"] > 0
	world.glow_enabled = values[&"glow"] == 1
	world.adjustment_enabled = true
	world.adjustment_brightness = Settings.brightness
	for probe: Node in get_tree().get_nodes_in_group(&"reflections"):
		(probe as ReflectionProbe).visible = values[&"reflections"] > 0
	moon.shadow_enabled = values[&"shadows"] >= (2 if advanced else 3)
	for lights: Node in get_tree().get_nodes_in_group(StoreLights.GROUP):
		(lights as StoreLights).max_casters = CASTERS[values[&"shadows"]] if advanced else mini(values[&"shadows"], 1)
	for cover: Node in get_tree().get_nodes_in_group(GroundCover.GROUP):
		(cover as GroundCover).set_density([0.15, 0.4, 0.7, 1.0][values[&"plants"]] as float)
	for film: Node in get_tree().get_nodes_in_group(&"film"):
		(film as CanvasItem).visible = values[&"film"] == 1
	for node: Node in get_tree().get_nodes_in_group(CCTVCamera.GROUP):
		var cctv: CCTVCamera = node as CCTVCamera
		cctv.viewport.size = CCTV_SIZES[values[&"cctv"]]
		cctv.camera.environment = _cctv_environment
	var camera: Camera3D = get_viewport().get_camera_3d()
	if camera != null:
		camera.far = FAR[values[&"distance"]]
		camera.fov = Settings.field_of_view
