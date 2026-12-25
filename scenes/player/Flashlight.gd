class_name Flashlight
extends SpotLight3D
## Runs on batteries, which the store sells.

@export var battery_seconds: float = 300.0
## Dims below this charge.
@export_range(0.0, 1.0) var weak_below: float = 0.15

var charge: float = 1.0

var _energy: float = 0.0
var _is_failing: bool = false
var _shown: int = -1


func _ready() -> void:
	_energy = light_energy
	EventBus.disturbance_changed.connect(_on_disturbance_changed)


func _process(delta: float) -> void:
	if not visible:
		return
	charge = maxf(charge - delta / battery_seconds, 0.0)
	var strength: float = 1.0
	if charge < weak_below:
		strength = lerpf(0.15, 0.7, charge / weak_below) * randf_range(0.8, 1.0)
	if _is_failing:
		strength = randf_range(0.0, 0.5)
	light_energy = _energy * strength
	if charge == 0.0:
		visible = false
		EventBus.message_shown.emit("The flashlight is dead. It needs batteries.")
	_announce()


func toggle() -> void:
	if charge > 0.0 or visible:
		visible = not visible
	AudioManager.play_ui(&"flashlight")
	_shown = -1
	_announce()


func recharge(amount: float) -> void:
	charge = minf(charge + amount, 1.0)
	_shown = -1
	_announce()


func _announce() -> void:
	var percent: int = ceili(charge * 100.0)
	if percent != _shown:
		_shown = percent
		EventBus.battery_changed.emit(charge, visible)


func _on_disturbance_changed(kind: StringName, is_active: bool) -> void:
	if kind == &"flashlight":
		_is_failing = is_active
