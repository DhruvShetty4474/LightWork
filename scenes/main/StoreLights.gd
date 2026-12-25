class_name StoreLights
extends Node3D
## Flickers the store lights on request, and cuts them when the breaker is thrown.

const BLACKOUT_SECONDS: float = 1.5
## Below this brightness the glowing lamp meshes go out too.
const PANEL_CUTOFF: float = 0.3

var _energies: Dictionary[Light3D, float] = {}
var _panels: Array[MeshInstance3D] = []
var _is_flickering: bool = false
var _is_dark: bool = false
var _level: float = 1.0
var _flicker: float = 1.0
var _hold: float = 0.0
var _blackout: float = 0.0


func _ready() -> void:
	for child: Node in get_children():
		if child is Light3D:
			_energies[child as Light3D] = (child as Light3D).light_energy
		elif child is MeshInstance3D:
			_panels.append(child as MeshInstance3D)
	EventBus.disturbance_changed.connect(_on_disturbance_changed)
	EventBus.player_action.connect(_on_player_action)


func _process(delta: float) -> void:
	_blackout = maxf(_blackout - delta, 0.0)
	_hold -= delta
	if _hold <= 0.0:
		_hold = randf_range(0.04, 0.25)
		_flicker = randf_range(0.05, 1.0) if _is_flickering else 1.0
	var level: float = 0.0 if _blackout > 0.0 or _is_dark else _flicker
	if level == _level:
		return
	_level = level
	for light: Light3D in _energies:
		light.light_energy = _energies[light] * level
	for panel: MeshInstance3D in _panels:
		panel.visible = level > PANEL_CUTOFF


func _on_disturbance_changed(kind: StringName, is_active: bool) -> void:
	if kind == &"lights":
		_is_flickering = is_active
	elif kind == &"blackout":
		_is_dark = is_active


func _on_player_action(action: StringName, _target: Node) -> void:
	if action == Responses.BREAKER:
		_blackout = BLACKOUT_SECONDS
