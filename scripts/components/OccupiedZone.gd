class_name OccupiedZone
extends Area3D
## A room something uses for a while. It can be heard in there from outside. The cameras show an empty
## room, and walking in on it ends with the lights out. Driven by ForbiddenZoneRule.

## Time to get out if you were already inside when it came.
const GRACE_SECONDS: float = 8.0
const INTRUSION_SECONDS: float = 0.6
const DARK_SECONDS: float = 2.2
const NOISES: Array[StringName] = [&"place_box", &"box_open", &"step_concrete", &"step_concrete", &"room_murmur", &"bag_rustle"]

@export var slam_sound: StringName = &"door_metal_close"

var is_taken: bool = false

var _rule: ForbiddenZoneRule
var _grace: float = 0.0
var _inside: float = 0.0
var _until_noise: float = 0.0


func _ready() -> void:
	EventBus.zone_occupied.connect(_on_zone_occupied)
	EventBus.shift_ended.connect(func(_survived: bool) -> void: is_taken = false)


func _physics_process(delta: float) -> void:
	if not is_taken:
		return
	var is_intruding: bool = has_overlapping_bodies()
	_grace -= delta
	_inside = _inside + delta if is_intruding and _grace <= 0.0 else 0.0
	if _inside >= INTRUSION_SECONDS:
		_spring()
		return
	_until_noise -= delta
	if _until_noise <= 0.0 and not is_intruding:
		_until_noise = randf_range(1.5, 5.0)
		AudioManager.play_at(NOISES.pick_random() as StringName, global_position, 7.0, 0.9)


func _on_zone_occupied(rule: ForbiddenZoneRule, is_occupied: bool) -> void:
	if not is_in_group(rule.zone_group):
		return
	is_taken = is_occupied
	_rule = rule
	_inside = 0.0
	_grace = 0.0
	if is_occupied and has_overlapping_bodies():
		_grace = GRACE_SECONDS
		EventBus.message_shown.emit("The room is taken now. Get out.")


## The door slams, the lights die, and somebody walks out past the clerk.
func _spring() -> void:
	is_taken = false
	AudioManager.play_at(slam_sound, global_position, 8.0, 0.6)
	ShiftManager.set_disturbance(&"blackout", true)
	var tween: Tween = create_tween()
	tween.tween_interval(DARK_SECONDS * 0.6)
	tween.tween_callback(AudioManager.play_ui.bind(&"near_whisper"))
	tween.tween_callback(EventBus.player_hurt.emit)
	tween.tween_interval(DARK_SECONDS * 0.4)
	tween.tween_callback(ShiftManager.set_disturbance.bind(&"blackout", false))
	tween.tween_callback(_rule.break_rule)
