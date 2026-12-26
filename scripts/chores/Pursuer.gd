class_name Pursuer
extends Node3D
## The one thing out there that really comes for the clerk. It is heard and never properly seen: a dark
## shape far off at most, gone at a second look. Light holds it still, and it won't go behind the counter.

signal finished

enum Step { CIRCLE, HUNT, WAIT, LEAVE }

const ENTITY_SCENE: PackedScene = preload("res://scenes/npcs/Entity.tscn")
const BODY: EntityData = preload("res://data/storage_tenant.tres")
const START_DISTANCE: float = 34.0
const CIRCLE_DISTANCE: float = 24.0
const CIRCLE_SECONDS: float = 16.0
const LONGEST_HUNT: float = 75.0
const WAIT_SECONDS: float = 9.0
const CATCH_DISTANCE: float = 1.0
const CATCH_HEIGHT: float = 1.5
const LIGHT_DISTANCE: float = 14.0
## Within these it lets itself be glimpsed.
const GLIMPSE_NEAR: float = 10.0
const GLIMPSE_FAR: float = 27.0
const GLIMPSE_SECONDS: float = 0.45
const HIDDEN_SECONDS: float = 14.0
const LAMPS_DISTANCE: float = 7.0
const STRIDE: float = 0.85
const REPATH_SECONDS: float = 0.4
const DARK_SECONDS: float = 1.6
const WAY_OUT: Vector3 = Vector3(-6.0, 0.0, 16.0)

var speed: float = 2.3
var step: Step = Step.CIRCLE

var _player: Player
var _grid: NavGrid
var _body: Entity
var _age: float = 0.0
var _hunted: float = 0.0
var _around: float = 0.0
var _walked: float = 0.0
var _until_voice: float = 4.0
var _until_path: float = 0.0
var _path: PackedVector3Array = []
## It is as close as the floor lets it get.
var _has_arrived: bool = false
var _glimpsed: float = 0.0
var _hidden: float = HIDDEN_SECONDS
var _is_lamp_shaken: bool = false
var _is_held: bool = false


## Comes out of the trees, from the side the clerk isn't looking at.
static func release(world: Node, player: Player, pace: float) -> Pursuer:
	var pursuer: Pursuer = Pursuer.new()
	pursuer.speed = pace
	pursuer._player = player
	world.add_child(pursuer)
	var back: Vector3 = player.global_basis.z
	pursuer._around = atan2(back.z, back.x)
	if not Forest.is_in_woods(player.global_position):
		# The woods are behind the building.
		pursuer._around = -PI * 0.5
	pursuer.global_position = pursuer._ring(START_DISTANCE)
	return pursuer


func _ready() -> void:
	_grid = get_tree().get_first_node_in_group(NavGrid.GROUP) as NavGrid
	_body = ENTITY_SCENE.instantiate() as Entity
	_body.setup(PlannedEncounter.new(BODY, null))
	_body.abilities.clear()
	add_child(_body)
	_body.collision_layer = 0
	var dark: StandardMaterial3D = StandardMaterial3D.new()
	dark.albedo_color = Color.BLACK
	dark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for mesh: Node in _body.visual.find_children("*", "MeshInstance3D", true, false):
		(mesh as MeshInstance3D).material_override = dark
	_show_body(false)
	# The cameras notice something moving. There is nothing on them.
	_body.visible_to_camera = true
	var tween: Tween = create_tween()
	tween.tween_property(AudioManager, "hush", 0.92, 5.0)


func _exit_tree() -> void:
	_shake_lamps(false)
	AudioManager.hush = 0.0


func _physics_process(delta: float) -> void:
	_age += delta
	var distance: float = _flat(global_position).distance_to(_flat(_player.global_position))
	_is_held = step == Step.HUNT and _is_lit(distance)
	match step:
		Step.CIRCLE:
			_around += delta * 0.09
			_walk(_ring(CIRCLE_DISTANCE), speed, delta)
			if _age > CIRCLE_SECONDS:
				step = Step.HUNT
		Step.HUNT:
			_hunt(distance, delta)
		Step.WAIT:
			_hunted += delta
			if _hunted > WAIT_SECONDS or not is_safe():
				step = Step.LEAVE if _hunted > WAIT_SECONDS else Step.HUNT
				_hunted = 0.0
		Step.LEAVE:
			_leave(delta)
			if _hunted == 0.0:
				create_tween().tween_property(AudioManager, "hush", 0.0, 4.0)
			_hunted += delta
			if _hunted > 5.0:
				finished.emit()
				queue_free()
	_shake_lamps(step != Step.CIRCLE and step != Step.LEAVE and distance < LAMPS_DISTANCE)
	_update_glimpse(distance, delta)
	_speak(distance, delta)


## The one place it leaves alone.
func is_safe() -> bool:
	return Responses.is_held(Responses.AT_COUNTER, _player, _body)


func _hunt(distance: float, delta: float) -> void:
	_hunted += delta
	if _hunted > LONGEST_HUNT:
		step = Step.LEAVE
		_hunted = 0.0
		return
	if _is_held:
		return
	if is_safe():
		_follow_path(delta)
		if distance < 2.4 or _has_arrived:
			step = Step.WAIT
			_hunted = 0.0
			AudioManager.play_at(&"knock", global_position + Vector3.UP, -8.0, 0.8)
		return
	if distance < CATCH_DISTANCE and absf(_player.global_position.y - global_position.y) < CATCH_HEIGHT:
		_catch()
	elif distance < 1.8 and _player.has_clear_line(global_position + Vector3.UP, _player.global_position + Vector3.UP):
		_walk(_player.global_position, speed, delta)
	else:
		_follow_path(delta)


## Along the floor of the lot, doors included. Among the trees it goes where it likes.
func _follow_path(delta: float) -> void:
	var is_here: bool = _grid.area.has_point(_flat(global_position))
	var is_there: bool = _grid.area.has_point(_flat(_player.global_position))
	_until_path -= delta
	if _until_path <= 0.0:
		_until_path = REPATH_SECONDS
		_path = _grid.find_path(global_position, _player.global_position) if is_here else PackedVector3Array()
		_has_arrived = is_here and _path.is_empty()
	if _path.is_empty():
		if not is_here or not is_there:
			_walk(_player.global_position, speed, delta)
		return
	_step_along(delta)


func _step_along(delta: float) -> void:
	var next: Vector3 = _path[0]
	for door: Node in get_tree().get_nodes_in_group(Door.GROUP):
		(door as Door).open_for(global_position, global_position + (next - global_position).limit_length(Entity.DOOR_REACH))
	for doors: Node in get_tree().get_nodes_in_group(SlidingDoors.GROUP):
		if (doors as Node3D).global_position.distance_to(global_position) < 1.6 and not (doors as SlidingDoors).is_open:
			(doors as SlidingDoors).open_for_nobody(2.5)
	_walk(next, speed, delta)
	if _flat(next).distance_to(_flat(global_position)) < 0.1:
		_path.remove_at(0)


## Out by the front doors, the way a customer would.
func _leave(delta: float) -> void:
	_until_path -= delta
	if _until_path <= 0.0:
		_until_path = REPATH_SECONDS
		_path = _grid.find_path(global_position, WAY_OUT) if _grid.area.has_point(_flat(global_position)) else PackedVector3Array()
	if not _path.is_empty():
		_step_along(delta)


func _walk(to: Vector3, pace: float, delta: float) -> void:
	var spot: Vector2 = _flat(global_position).move_toward(_flat(to), pace * delta)
	_walked += spot.distance_to(_flat(global_position))
	_body.face(to)
	var floor_height: float = _grid.get_floor(global_position) if _grid.area.has_point(spot) else -0.14
	global_position = Vector3(spot.x, floor_height, spot.y)
	if _walked > STRIDE:
		_walked = 0.0
		Footsteps.play(self, global_position, 0.82, 5.0, &"Horror")


func _speak(distance: float, delta: float) -> void:
	_until_voice -= delta
	if _until_voice > 0.0 or step == Step.LEAVE:
		return
	_until_voice = randf_range(6.0, 11.0)
	if distance > 13.0:
		AudioManager.play_at(&"woods_voice", global_position + Vector3.UP * 1.6)
	else:
		AudioManager.play_at(&"near_whisper", global_position + Vector3.UP * 1.6)


func _is_lit(distance: float) -> bool:
	return (
		_player.flashlight.visible and distance < LIGHT_DISTANCE
		and _player.sees_point(global_position + Vector3.UP * 1.3, cos(deg_to_rad(_player.flashlight.spot_angle)))
	)


## A shape where the light doesn't reach. Looking twice is enough to lose it.
func _update_glimpse(distance: float, delta: float) -> void:
	_hidden -= delta
	var may_show: bool = (
		_hidden <= 0.0 and step != Step.LEAVE and distance > GLIMPSE_NEAR and distance < GLIMPSE_FAR and not _is_lit(distance)
	)
	if may_show and _player.sees_point(global_position + Vector3.UP * 1.3, 0.8):
		_glimpsed += delta
	if _glimpsed > GLIMPSE_SECONDS or (_glimpsed > 0.0 and not may_show):
		_glimpsed = 0.0
		_hidden = HIDDEN_SECONDS
		may_show = false
	if may_show != _body.visible_to_eye:
		_show_body(may_show)


func _show_body(is_shown: bool) -> void:
	_body.visible_to_eye = is_shown
	_body.visual.set_visibility(is_shown, false)
	_body.visual.visible = is_shown


func _shake_lamps(is_near: bool) -> void:
	if is_near == _is_lamp_shaken:
		return
	_is_lamp_shaken = is_near
	ShiftManager.set_disturbance(&"lights", is_near)


## Nobody sees what happens. The clerk comes to where it is safe, and some of the night is missing.
func _catch() -> void:
	set_physics_process(false)
	_show_body(false)
	_body.sounds.attack()
	ShiftManager.set_disturbance(&"blackout", true)
	EventBus.caught.emit(DARK_SECONDS)
	EventBus.player_hurt.emit()
	await get_tree().create_timer(DARK_SECONDS, false).timeout
	ShiftManager.set_disturbance(&"blackout", false)
	var bed: Node3D = get_tree().get_first_node_in_group(&"wake_spot") as Node3D
	_player.velocity = Vector3.ZERO
	_player.global_transform = bed.global_transform
	EventBus.message_shown.emit("You're on the floor behind the counter. You don't remember walking back.")
	EventBus.rule_violated.emit(&"caught")
	finished.emit()
	queue_free()


func _ring(distance: float) -> Vector3:
	return _player.global_position + Vector3(cos(_around), 0.0, sin(_around)) * distance


static func _flat(point: Vector3) -> Vector2:
	return Vector2(point.x, point.z)
