class_name Door
extends AnimatableBody3D
## Hinged door. The node origin is the hinge; the panel extends along local +X.
## It swings away from whoever opens it, unless opens_to_front is set.

@export var open_angle_degrees: float = 95.0
@export var swing_seconds: float = 0.5
## Always swing toward local +Z, like a fridge door.
@export var opens_to_front: bool = false
@export var open_sound: StringName = &"door_open"
@export var close_sound: StringName = &"door_close"
## Swings shut by itself after this many seconds. 0 stays open.
@export var closes_after: float = 0.0

const GROUP: StringName = &"doors"
## Fridges and the like.
const CASE_GROUP: StringName = &"case_doors"
const DOORWAY: Vector3 = Vector3(0.55, 1.1, 0.0)
const DOORWAY_RADIUS: float = 0.6

var is_open: bool = false

var _closed_yaw: float = 0.0
var _doorway: Vector3 = Vector3.ZERO
var _tween: Tween
var _until_close: float = 0.0

@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	_closed_yaw = rotation.y
	_doorway = to_global(DOORWAY)
	set_process(false)
	interactable.interacted.connect(func(player: Node3D) -> void: _swing(player.global_position))
	# Doors that block a doorway, unlike fridge doors, sit on the World layer.
	add_to_group(GROUP if get_collision_layer_value(1) else CASE_GROUP)


func _process(delta: float) -> void:
	_until_close -= delta
	if _until_close <= 0.0:
		close()


func get_doorway() -> Vector3:
	return _doorway


## Opens the door if a path passes through its doorway.
func open_for(from: Vector3, next_point: Vector3) -> void:
	var gap: Vector3 = _doorway - next_point
	if not is_open and Vector2(gap.x, gap.z).length() < DOORWAY_RADIUS:
		_swing(from)


## from is where whoever opens it stands. Without it the door swings to the front.
func open(from: Vector3 = Vector3.INF) -> void:
	if is_open:
		_until_close = closes_after
	else:
		_swing(to_global(Vector3.BACK) if from == Vector3.INF else from)


func close() -> void:
	if is_open:
		_swing(_doorway)


func _swing(from: Vector3) -> void:
	is_open = not is_open
	var yaw: float = _closed_yaw
	if is_open:
		var side: float = 1.0 if to_local(from).z > 0.0 else -1.0
		if opens_to_front:
			side = -1.0
		yaw += deg_to_rad(open_angle_degrees) * side
	_until_close = closes_after
	set_process(is_open and closes_after > 0.0)
	interactable.prompt_text = "Close door" if is_open else "Open door"
	AudioManager.play_at(open_sound if is_open else close_sound, _doorway)
	if _tween != null:
		_tween.kill()
	_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_tween.set_trans(Tween.TRANS_SINE).tween_property(self, "rotation:y", yaw, swing_seconds)
