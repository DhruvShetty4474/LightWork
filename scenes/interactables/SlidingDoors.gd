class_name SlidingDoors
extends Node3D
## Automatic double doors. They open and chime when a body enters the sensor,
## and close once the sensor is empty.

@export var slide_distance: float = 1.02
@export var slide_seconds: float = 0.6

var is_open: bool = false

var _left_closed_x: float = 0.0
var _right_closed_x: float = 0.0
var _tween: Tween

@onready var left: AnimatableBody3D = $Left
@onready var right: AnimatableBody3D = $Right
@onready var sensor: Area3D = $Sensor
@onready var chime: AudioStreamPlayer3D = $Chime
@onready var slide_sound: AudioStreamPlayer3D = $SlideSound


func _ready() -> void:
	_left_closed_x = left.position.x
	_right_closed_x = right.position.x
	sensor.body_entered.connect(_on_sensor_changed)
	sensor.body_exited.connect(_on_sensor_changed)


func _on_sensor_changed(_body: Node3D) -> void:
	var should_open: bool = sensor.has_overlapping_bodies()
	if should_open == is_open:
		return
	is_open = should_open
	if is_open:
		chime.play()
	slide_sound.play()
	var offset: float = slide_distance if is_open else 0.0
	if _tween != null:
		_tween.kill()
	_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).set_parallel()
	_tween.set_trans(Tween.TRANS_SINE)
	_tween.tween_property(left, "position:x", _left_closed_x - offset, slide_seconds)
	_tween.tween_property(right, "position:x", _right_closed_x + offset, slide_seconds)
