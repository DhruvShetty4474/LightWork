class_name StoreLights
extends Node3D
## Flickers the store lights on request, and cuts them when the breaker is thrown.

const GROUP: StringName = &"store_lights"
const BLACKOUT_SECONDS: float = 1.5
const DEAD_SHARE: float = 0.12
const CASTER_SECONDS: float = 0.25
## Glossy things keep a little of the picture of the lit store.
const DARK_REFLECTIONS: float = 0.12

## Glowing tubes, signs and fridges. They go dark with the lamps.
@export var lit_materials: Array[StandardMaterial3D] = []

var _energies: Dictionary[Light3D, float] = {}
var _glows: Dictionary[StandardMaterial3D, float] = {}
var _colors: Dictionary[StandardMaterial3D, Color] = {}
## Lamps set to cast shadows. Only the nearest few do, as many as the graphics settings allow.
var _casters: Array[Light3D] = []
var max_casters: int = 1
var _probes: Dictionary[ReflectionProbe, float] = {}
var _caster_timer: float = 0.0
var _is_flickering: bool = false
var _is_dark: bool = false
var _level: float = 1.0
var _flicker: float = 1.0
var _hold: float = 0.0
var _blackout: float = 0.0


func _ready() -> void:
	add_to_group(GROUP)
	for probe: Node in get_tree().get_nodes_in_group(&"reflections"):
		_probes[probe as ReflectionProbe] = (probe as ReflectionProbe).intensity
	for child: Node in get_children():
		if child is Light3D:
			_energies[child as Light3D] = (child as Light3D).light_energy
			if (child as Light3D).shadow_enabled:
				_casters.append(child as Light3D)
	for material: StandardMaterial3D in lit_materials:
		_glows[material] = material.emission_energy_multiplier
		_colors[material] = material.albedo_color
	EventBus.disturbance_changed.connect(_on_disturbance_changed)
	EventBus.player_action.connect(_on_player_action)


func _process(delta: float) -> void:
	_caster_timer -= delta
	if _caster_timer <= 0.0:
		_caster_timer = CASTER_SECONDS
		_choose_casters()
	_blackout = maxf(_blackout - delta, 0.0)
	_hold -= delta
	if _hold <= 0.0:
		_hold = randf_range(0.04, 0.25)
		_flicker = randf_range(0.05, 1.0) if _is_flickering else 1.0
	var level: float = 0.0 if _blackout > 0.0 or _is_dark else _flicker
	if level == _level:
		return
	_apply(level)


# The materials are shared with the next session.
func _exit_tree() -> void:
	_apply(1.0)


func _choose_casters() -> void:
	var camera: Camera3D = get_viewport().get_camera_3d()
	if camera == null:
		return
	_casters.sort_custom(func(a: Light3D, b: Light3D) -> bool: return _distance(camera, a) < _distance(camera, b))
	for i: int in _casters.size():
		_casters[i].shadow_enabled = i < max_casters


func _distance(camera: Camera3D, light: Light3D) -> float:
	return camera.global_position.distance_squared_to(light.global_position)


func _apply(level: float) -> void:
	_level = level
	for light: Light3D in _energies:
		light.light_energy = _energies[light] * level
	for probe: ReflectionProbe in _probes:
		probe.intensity = _probes[probe] * lerpf(DARK_REFLECTIONS, 1.0, level)
	for material: StandardMaterial3D in _glows:
		material.emission_energy_multiplier = _glows[material] * level
		material.albedo_color = _colors[material] * lerpf(DEAD_SHARE, 1.0, level)
		material.albedo_color.a = _colors[material].a


func _on_disturbance_changed(kind: StringName, is_active: bool) -> void:
	if kind == &"lights":
		_is_flickering = is_active
	elif kind == &"blackout":
		_is_dark = is_active


func _on_player_action(action: StringName, _target: Node) -> void:
	if action == Responses.BREAKER:
		_blackout = BLACKOUT_SECONDS
