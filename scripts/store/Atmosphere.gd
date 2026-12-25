class_name Atmosphere
extends Node3D
## Weather, background sound and the store-wide oddities of a session. Most of the time it does
## very little: quiet is part of it.

const EVENTS: Array[StringName] = [
	&"flicker", &"outage", &"car", &"knock", &"doors", &"fall", &"hush", &"cry"
]
const WEATHER_FOG: Dictionary[StringName, float] = {
	&"clear": 0.004, &"fog": 0.03, &"rain": 0.012, &"storm": 0.015
}
## How thick the air is where lamps shine through it.
const WEATHER_MIST: Dictionary[StringName, float] = {
	&"clear": 0.012, &"fog": 0.05, &"rain": 0.022, &"storm": 0.026
}
## The ground never quite dries out.
const WEATHER_WET: Dictionary[StringName, float] = {
	&"clear": 0.12, &"fog": 0.3, &"rain": 0.8, &"storm": 1.0
}
const CLOUD_COVER: Dictionary[StringName, float] = {
	&"clear": 0.42, &"fog": 0.75, &"rain": 0.95, &"storm": 1.0
}
const RAIN_AMOUNT: Dictionary[StringName, float] = {&"rain": 0.6, &"storm": 1.0}
const ROAD_Z: float = 23.0
const ROAD_Y: float = -0.15
const ROAD_HALF: float = 75.0
const LAMP_HEIGHT: float = 0.75
## Hour of the shift at which the sky starts to change.
const DAWN_FROM: float = 4.2
const DAWN_UNTIL: float = 6.0
const DAWN_AMBIENT: Color = Color(0.5, 0.4, 0.46)
const CLOUD_SPEED: float = 0.0016
const STREAKS: int = 1400

static var is_raining: bool = false

@export var environment: WorldEnvironment
@export var moon: DirectionalLight3D
## Shine when it rains.
@export var wet_materials: Array[ShaderMaterial] = []
## Cars that drive past. They face +x.
@export var traffic: Array[PackedScene] = []
@export var rain_shader: Shader

@export_group("Tuning")
@export var outage_seconds: Vector2 = Vector2(6.0, 11.0)
@export var flicker_seconds: Vector2 = Vector2(3.0, 7.0)
@export var hush_seconds: Vector2 = Vector2(8.0, 14.0)
@export var thunder_gap: Vector2 = Vector2(22.0, 60.0)
## Above this tension the low drone creeps in.
@export_range(0.0, 1.0) var dread_from: float = 0.4
@export_range(0.0, 1.0) var heartbeat_from: float = 0.55

## 0 is an ordinary night at work. 1 is as bad as it gets.
var tension: float = 0.0

var _pending: Array[Dictionary] = []
var _weather: StringName = &"clear"
var _rain: MultiMeshInstance3D
var _outside: float = 0.0
var _until_thunder: float = 0.0
var _moon_energy: float = 0.0
var _moon_share: float = 1.0
var _dawn: float = 0.0
var _drift: float = 0.0
var _night_ambient: Color
var _sky: ShaderMaterial
var _fear: float = 0.0
var _shock: float = 0.0
var _walls: AudioEffectLowPassFilter


func _ready() -> void:
	_moon_energy = moon.light_energy
	_night_ambient = environment.environment.ambient_light_color
	_sky = environment.environment.sky.sky_material as ShaderMaterial
	_walls = AudioServer.get_bus_effect(AudioServer.get_bus_index(&"Environment"), 0) as AudioEffectLowPassFilter
	EventBus.shift_started.connect(_on_shift_started)
	EventBus.shift_ended.connect(_on_shift_ended)
	EventBus.clock_changed.connect(_on_clock_changed)
	EventBus.fear_changed.connect(func(fear: float) -> void: _fear = fear)
	EventBus.house_rule_broken.connect(func(_rule: HouseRule) -> void: _shock = maxf(_shock, 0.5))
	EventBus.rule_violated.connect(_on_rule_violated)


func _process(delta: float) -> void:
	var camera: Camera3D = get_viewport().get_camera_3d()
	if camera == null:
		return
	var is_outside: bool = not AudioManager.is_indoors(camera.global_position)
	_outside = move_toward(_outside, 1.0 if is_outside else 0.0, delta * 1.6)
	_walls.cutoff_hz = lerpf(1400.0, 20500.0, _outside * _outside)
	_shock = maxf(_shock - delta * 0.03, 0.0)
	tension = lerpf(tension, _measure_tension(), minf(delta * 0.6, 1.0))
	_mix()
	_drift += delta * CLOUD_SPEED * (2.5 if _weather == &"storm" else 1.0)
	_sky.set_shader_parameter(&"drift", _drift)
	if _weather == &"storm" and ShiftManager.is_running:
		_until_thunder -= delta
		if _until_thunder <= 0.0:
			_until_thunder = randf_range(thunder_gap.x, thunder_gap.y)
			_strike()


func get_weather() -> StringName:
	return _weather


func set_weather(weather: StringName) -> void:
	_weather = weather
	var rain: float = RAIN_AMOUNT.get(weather, 0.0)
	is_raining = rain > 0.0
	environment.environment.fog_density = WEATHER_FOG.get(weather, 0.004)
	environment.environment.volumetric_fog_density = WEATHER_MIST.get(weather, 0.012)
	_moon_share = 0.4 if is_raining else 0.6 if weather == &"fog" else 1.0
	_sky.set_shader_parameter(&"cover", CLOUD_COVER.get(weather, 0.5))
	set_dawn(_dawn)
	_until_thunder = randf_range(thunder_gap.x, thunder_gap.y) * 0.5
	for material: ShaderMaterial in wet_materials:
		material.set_shader_parameter(&"wetness", WEATHER_WET.get(weather, 0.12))
	if is_raining and _rain == null:
		_rain = _make_rain()
		add_child(_rain)
	if _rain != null:
		_rain.visible = is_raining
		(_rain.material_override as ShaderMaterial).set_shader_parameter(&"amount", rain)


## 0 is night, 1 is six in the morning.
func set_dawn(share: float) -> void:
	_dawn = share
	_sky.set_shader_parameter(&"dawn", share)
	moon.light_energy = _moon_energy * _moon_share * (1.0 - share * 0.75)
	environment.environment.ambient_light_color = _night_ambient.lerp(DAWN_AMBIENT, share)


## Makes something odd happen now.
func play_event(kind: StringName) -> void:
	match kind:
		&"flicker":
			AudioManager.play_at(&"light_buzz", Vector3(0.5, 2.8, -4.4))
			_disturb(&"lights", randf_range(flicker_seconds.x, flicker_seconds.y))
		&"outage":
			_cut_power()
		&"car":
			_drive_past()
		&"knock":
			_knock()
		&"doors":
			for doors: Node in get_tree().get_nodes_in_group(SlidingDoors.GROUP):
				(doors as SlidingDoors).open_for_nobody(3.5)
		&"fall":
			_drop_something()
		&"hush":
			_go_quiet(randf_range(hush_seconds.x, hush_seconds.y))
		&"cry":
			AudioManager.play_at(&"distant_cry", Vector3([-30.0, 34.0].pick_random() as float, 2.0, randf_range(-30.0, 26.0)))


## How wrong things are: how late it is, what is loose in the store and how the clerk is taking it.
func _measure_tension() -> float:
	if not ShiftManager.is_running:
		return 0.0
	var lateness: float = (ShiftManager.hour * 60.0 + ShiftManager.minute) / (ShiftManager.shift.end_hour * 60.0)
	var danger: float = 0.0
	for node: Node in get_tree().get_nodes_in_group(&"entities"):
		var entity: Entity = node as Entity
		if entity.data != null and not entity.data.is_customer():
			danger = maxf(danger, 0.65 if entity.visual.is_dangerous else 0.3)
	return clampf(lateness * 0.3 + danger + _fear * 0.4 + _shock * 0.4, 0.0, 1.0)


func _mix() -> void:
	var is_running: bool = ShiftManager.is_running
	var is_powered: bool = not ShiftManager.is_disturbed(&"blackout")
	# Crickets know. They stop when something is out there.
	var crickets: float = 0.0 if is_raining or tension > 0.55 else lerpf(0.25, 1.0, _outside)
	AudioManager.set_loop(&"crickets", crickets if is_running else 0.4)
	AudioManager.set_loop(&"wind", lerpf(0.35, 1.0, _outside) * (1.0 if _weather == &"storm" else 0.6))
	AudioManager.set_loop(&"rain", lerpf(0.3, 1.0, _outside) * (RAIN_AMOUNT.get(_weather, 0.0) as float))
	AudioManager.set_loop(&"rain_roof", (1.0 - _outside) * (RAIN_AMOUNT.get(_weather, 0.0) as float))
	AudioManager.set_loop(&"store_hum", (1.0 - _outside) * 0.8 if is_powered else 0.0)
	AudioManager.set_loop(&"dread", smoothstep(dread_from, 1.0, tension) if is_running else 0.0)
	AudioManager.set_loop(&"heartbeat", smoothstep(heartbeat_from, 0.95, _fear) if is_running else 0.0)


func _on_shift_started() -> void:
	_pending = ShiftManager.plan.events.duplicate()
	_shock = 0.0
	_dawn = 0.0
	AudioManager.hush = 0.0
	set_weather(ShiftManager.plan.weather)


func _on_shift_ended(_survived: bool) -> void:
	_pending.clear()


func _on_clock_changed(hour: int, minute: int) -> void:
	var now: int = hour * 60 + minute
	set_dawn(smoothstep(DAWN_FROM, DAWN_UNTIL, now / 60.0))
	while not _pending.is_empty() and int(_pending[0]["minute"]) <= now:
		var event: Dictionary = _pending[0]
		_pending.remove_at(0)
		play_event(event["kind"] as StringName)


func _on_rule_violated(_rule_id: StringName) -> void:
	_shock = 1.0
	AudioManager.play_ui(&"violation")


func _disturb(kind: StringName, seconds: float) -> void:
	ShiftManager.set_disturbance(kind, true)
	var tween: Tween = create_tween()
	tween.tween_interval(seconds)
	tween.tween_callback(ShiftManager.set_disturbance.bind(kind, false))


func _cut_power() -> void:
	var seconds: float = randf_range(outage_seconds.x, outage_seconds.y)
	AudioManager.play_ui(&"power_down")
	EventBus.message_shown.emit("The power is out.")
	_disturb(&"blackout", seconds)
	var tween: Tween = create_tween()
	tween.tween_interval(seconds)
	tween.tween_callback(AudioManager.play_ui.bind(&"power_up"))


func _knock() -> void:
	var doors: Array[Node] = get_tree().get_nodes_in_group(Door.GROUP)
	doors = doors.filter(func(door: Node) -> bool: return not (door as Door).is_open)
	if not doors.is_empty():
		AudioManager.play_at(&"knock", (doors.pick_random() as Door).get_doorway())


## Something falls off a shelf by itself. It is a real product, and it lands where it lands.
func _drop_something() -> void:
	var stock: StoreStock = StoreStock.find(get_tree())
	var shelf: ProductShelf = stock.pick_shelf() if stock != null else null
	if shelf != null:
		shelf.knock_off(1.0)


func _go_quiet(seconds: float) -> void:
	var tween: Tween = create_tween()
	tween.tween_property(AudioManager, "hush", 1.0, 1.5)
	tween.tween_interval(seconds)
	tween.tween_property(AudioManager, "hush", 0.0, 5.0)


## A car sweeps its headlights over the forecourt and is gone.
func _drive_past() -> void:
	var direction: float = [-1.0, 1.0].pick_random() as float
	var car: Node3D = Node3D.new()
	add_child(car)
	car.position = Vector3(-ROAD_HALF * direction, ROAD_Y + LAMP_HEIGHT, ROAD_Z - 1.8 * -direction)
	car.rotation.y = -PI * 0.5 * direction
	if not traffic.is_empty():
		var model: Node3D = (traffic.pick_random() as PackedScene).instantiate() as Node3D
		model.rotation.y = PI * 0.5
		model.position.y = -LAMP_HEIGHT
		car.add_child(model)
	var lamps: SpotLight3D = SpotLight3D.new()
	lamps.position.z = -2.4
	lamps.spot_range = 26.0
	lamps.spot_angle = 36.0
	lamps.light_energy = 14.0
	lamps.light_volumetric_fog_energy = 3.0
	lamps.light_color = Color(1.0, 0.95, 0.82)
	car.add_child(lamps)
	var tail: OmniLight3D = OmniLight3D.new()
	tail.position = Vector3(0.0, 0.0, 3.6)
	tail.omni_range = 5.0
	tail.light_color = Color(1.0, 0.08, 0.04)
	car.add_child(tail)
	var engine: AudioStreamPlayer3D = AudioStreamPlayer3D.new()
	var sound: SoundData = AudioManager.sounds.get(&"car_pass")
	if sound != null:
		engine.stream = sound.streams.pick_random() as AudioStream
		engine.volume_db = sound.volume_db
		engine.unit_size = sound.unit_size
		engine.max_distance = sound.max_distance
		engine.bus = sound.bus
		engine.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_IDLE_STEP
	car.add_child(engine)
	engine.play()
	var tween: Tween = create_tween()
	tween.tween_property(car, "position:x", ROAD_HALF * direction, 9.0)
	tween.tween_callback(car.queue_free)


func _strike() -> void:
	var usual: float = moon.light_energy
	var tween: Tween = create_tween()
	for flash: float in [5.0, 0.8, 7.0, 0.4]:
		tween.tween_property(moon, "light_energy", flash, 0.05)
		tween.tween_interval(randf_range(0.02, 0.09))
	tween.tween_property(moon, "light_energy", usual, 0.35)
	tween.tween_interval(randf_range(0.4, 2.8))
	tween.tween_callback(AudioManager.play_ui.bind(&"thunder"))


func _make_rain() -> MultiMeshInstance3D:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 4
	var quad: QuadMesh = QuadMesh.new()
	quad.size = Vector2(0.008, 0.5)
	var streaks: MultiMesh = MultiMesh.new()
	streaks.transform_format = MultiMesh.TRANSFORM_3D
	streaks.mesh = quad
	streaks.instance_count = STREAKS
	for i: int in STREAKS:
		var spot: Vector3 = Vector3(rng.randf() * 22.0, rng.randf() * 9.0, rng.randf() * 22.0)
		streaks.set_instance_transform(i, Transform3D(Basis.IDENTITY, spot))
	var material: ShaderMaterial = ShaderMaterial.new()
	material.shader = rain_shader
	var rain: MultiMeshInstance3D = MultiMeshInstance3D.new()
	rain.multimesh = streaks
	rain.material_override = material
	rain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# It follows the camera, so it is never out of view.
	rain.custom_aabb = AABB(Vector3(-60, -5, -60), Vector3(120, 30, 120))
	return rain
