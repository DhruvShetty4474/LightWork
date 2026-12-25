class_name SlidingDoors
extends Node3D
## Automatic double doors. They open and chime when a body enters the sensor,
## and close once the sensor is empty.

const GROUP: StringName = &"sliding_doors"

@export var slide_distance: float = 1.02
@export var slide_seconds: float = 0.6

var is_open: bool = false

var _left_closed_x: float = 0.0
var _right_closed_x: float = 0.0
var _tween: Tween
## Seconds it stays open with nobody there.
var _held_open: float = 0.0

@onready var left: AnimatableBody3D = $Left
@onready var right: AnimatableBody3D = $Right
@onready var sensor: Area3D = $Sensor


func _ready() -> void:
	_left_closed_x = left.position.x
	_right_closed_x = right.position.x
	sensor.body_entered.connect(_on_sensor_changed)
	sensor.body_exited.connect(_on_sensor_changed)
	add_to_group(GROUP)
	set_process(false)


func _process(delta: float) -> void:
	_held_open -= delta
	if _held_open <= 0.0:
		set_process(false)
		_update()


## The sensor sees somebody. Nobody else does.
func open_for_nobody(seconds: float) -> void:
	_held_open = seconds
	set_process(true)
	_update()


func _on_sensor_changed(_body: Node3D) -> void:
	_update()


func _update() -> void:
	var should_open: bool = _held_open > 0.0 or sensor.has_overlapping_bodies()
	if should_open == is_open:
		return
	is_open = should_open
	if is_open:
		AudioManager.play_at(&"chime", global_position + Vector3.UP * 2.2)
	AudioManager.play_at(&"door_slide", global_position + Vector3.UP)
	var offset: float = slide_distance if is_open else 0.0
	if _tween != null:
		_tween.kill()
	_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).set_parallel()
	_tween.set_trans(Tween.TRANS_SINE)
	_tween.tween_property(left, "position:x", _left_closed_x - offset, slide_seconds)
	_tween.tween_property(right, "position:x", _right_closed_x + offset, slide_seconds)
