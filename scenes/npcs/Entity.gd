class_name Entity
extends AnimatableBody3D
## The physical body of a customer or entity. Encounter decides what it means.

signal arrived

const ATTACK_SECONDS: float = 0.9
const ACCELERATION: float = 2.6
## Radians per second.
const TURN_SPEED: float = 5.0
## How far ahead of itself it opens doors.
const DOOR_REACH: float = 0.8
const PERSONAL_SPACE: float = 0.75
## Metres per second that feet rise and fall at a kerb.
const STEP_SPEED: float = 1.1
## Closer than this it steps aside, this fast.
const ELBOW_ROOM: float = 0.55
const SIDE_STEP_SPEED: float = 0.9
const MAX_BLOCKED_SECONDS: float = 2.5

var data: EntityData
var behaviour: EntityBehaviour
var abilities: Array[EntityAbility] = []
var is_waiting: bool = false
## Held in place while the player is responding correctly.
var is_repelled: bool = false
var visible_to_eye: bool = true
var visible_to_camera: bool = true
## How it shops. Customers only.
var profile: CustomerProfile
## Why a customer is walking out, or empty.
var gave_up_because: StringName = &""

var _was_attended: bool = false
var _has_arrived: bool = false
var _blocked: float = 0.0

var _speed_scale: float = 1.0
var _path: PackedVector3Array = []
var _grid: NavGrid
var _speed: float = 1.0
var _is_leaving: bool = false
var _pace: float = 0.0
var _yaw: float = 0.0

@onready var visual: EntityVisual = $Visual
@onready var sounds: EntitySounds = $Sounds
@onready var hands: NpcHands = $Hands
@onready var interactable: Interactable = $Interactable


func setup(planned: PlannedEncounter) -> void:
	data = planned.entity
	profile = planned.profile
	_speed_scale = planned.intensity if not data.is_customer() else 1.0
	behaviour = data.behaviour.duplicate() as EntityBehaviour
	for ability: EntityAbility in data.abilities:
		abilities.append(ability.duplicate() as EntityAbility)


func _ready() -> void:
	visual.build(data.appearance)
	sounds.setup(data, visual.body_name)
	hands.setup(visual)
	interactable.can_interact = false
	interactable.interacted.connect(
		func(_player: Node3D) -> void: Checkout.find(get_tree()).serve(self)
	)
	interactable.alt_interacted.connect(
		func(_player: Node3D) -> void: EventBus.player_action.emit(Responses.REFUSE, self)
	)


# Not in the physics step, so that it is as smooth as the screen allows.
func _process(delta: float) -> void:
	rotation.y = rotate_toward(rotation.y, _yaw, TURN_SPEED * delta)
	if _path.is_empty():
		_pace = 0.0
		return
	var ahead: Vector3 = _path[0] - global_position
	ahead.y = 0.0
	face(_path[0])
	# Nobody walks sideways into a turn, or stops dead from full speed.
	var facing: float = maxf((-global_basis.z).dot(ahead.normalized()), 0.15)
	var top_speed: float = _speed * _speed_scale * facing
	if _path.size() == 1:
		top_speed = minf(top_speed, ahead.length() * 2.5 + 0.3)
	top_speed *= _give_way(delta)
	_pace = top_speed if top_speed < _pace else move_toward(_pace, top_speed, ACCELERATION * delta)
	visual.walk_speed = _pace
	sounds.add_distance(_pace * delta)
	for door: Node in get_tree().get_nodes_in_group(Door.GROUP):
		(door as Door).open_for(global_position, global_position + ahead.limit_length(DOOR_REACH))
	var walked: Vector2 = Vector2(global_position.x, global_position.z).move_toward(Vector2(_path[0].x, _path[0].z), _pace * delta)
	walked = _step_aside(walked, delta)
	global_position = Vector3(walked.x, move_toward(global_position.y, _grid.get_floor(global_position), STEP_SPEED * delta), walked.y)
	if walked.distance_to(Vector2(_path[0].x, _path[0].z)) < 0.05:
		_path.remove_at(0)
		if _path.is_empty():
			visual.is_walking = false
			_has_arrived = true
			arrived.emit()


func _exit_tree() -> void:
	_stop_abilities()


func appear(player: Player) -> void:
	global_position = find_point(behaviour.spawn_group, player)
	face(player.global_position, true)
	for ability: EntityAbility in abilities:
		ability.start(self)
	behaviour.enter(self)


func tick(player: Player, delta: float, dangerous: bool) -> void:
	if is_repelled:
		stop()
	else:
		behaviour.tick(self, player, delta, dangerous)
		for ability: EntityAbility in abilities:
			ability.tick(self, player, delta)
	visual.set_lit(player.is_shining_on(self))
	visual.is_dangerous = dangerous
	visual.is_talking = sounds.voice.playing
	visual.look_point = player.camera.global_position
	sounds.tick(delta, dangerous)


func leave() -> void:
	if not _is_leaving:
		_is_leaving = true
		_stop_abilities()
		behaviour.leave(self)


## It got the player: a scream, its face right in front of theirs, then nothing.
func attack(player: Player) -> void:
	_is_leaving = true
	set_waiting(false)
	stop()
	_stop_abilities()
	hands.drop_all(get_tree().current_scene)
	# Its body is in the player's face, and must not shove them through a wall.
	collision_layer = 0
	sounds.attack()
	if not visual.has_body():
		queue_free()
		return
	set_visibility(true, true)
	_loom(0.0, player)
	visual.begin_attack()
	var tween: Tween = create_tween()
	tween.tween_method(_loom.bind(player), 0.0, 1.0, ATTACK_SECONDS)
	tween.tween_callback(queue_free)


func fade_out() -> void:
	stop()
	var tween: Tween = create_tween()
	tween.tween_property(visual, "scale", Vector3(0.05, 1.3, 0.05), 0.5)
	tween.tween_callback(queue_free)


func move_to(target: Vector3, speed: float) -> void:
	_grid = get_tree().get_first_node_in_group(NavGrid.GROUP) as NavGrid
	_path = _grid.find_path(global_position, target) if _grid != null else PackedVector3Array()
	_speed = speed
	_has_arrived = _path.is_empty()
	visual.is_walking = not _path.is_empty()


func stop() -> void:
	_path.clear()
	visual.is_walking = false


## True once it has reached wherever it was last sent.
func has_arrived() -> bool:
	return _has_arrived


## Somebody is dealing with it, so it waits more patiently.
func attend() -> void:
	_was_attended = true


func was_attended() -> bool:
	var was: bool = _was_attended
	_was_attended = false
	return was


func give_up(why: StringName) -> void:
	gave_up_because = why


## Customers stop short of each other instead of walking through. They don't wait forever.
func _give_way(delta: float) -> float:
	if not data.is_customer():
		return 1.0
	for node: Node in get_tree().get_nodes_in_group(&"entities"):
		var other: Entity = node as Entity
		if other == self or other.data == null or not other.data.is_customer():
			continue
		var to: Vector3 = other.global_position - global_position
		if to.length() < PERSONAL_SPACE and (-global_basis.z).dot(to.normalized()) > 0.5:
			_blocked += delta
			return 0.0 if _blocked < MAX_BLOCKED_SECONDS else 1.0
	_blocked = maxf(_blocked - delta * 0.5, 0.0)
	return 1.0


## Shoulders past somebody instead of walking through them.
func _step_aside(to: Vector2, delta: float) -> Vector2:
	if not data.is_customer():
		return to
	for node: Node in get_tree().get_nodes_in_group(&"entities"):
		var other: Entity = node as Entity
		if other == self or other.data == null or not other.data.is_customer():
			continue
		var gap: Vector2 = to - Vector2(other.global_position.x, other.global_position.z)
		if gap.length() >= ELBOW_ROOM:
			continue
		# Both at exactly the same spot have to pick different ways.
		var away: Vector2 = gap.normalized() if gap.length() > 0.01 else Vector2.from_angle(float(get_instance_id() % 628) / 100.0)
		var moved: Vector2 = to + away * minf(SIDE_STEP_SPEED * delta, ELBOW_ROOM - gap.length())
		if _grid.is_walkable(moved):
			to = moved
	return to


func is_moving() -> bool:
	return not _path.is_empty()


func teleport(point: Vector3) -> void:
	stop()
	global_position = point


## Turns toward a point, or is suddenly facing it.
func face(point: Vector3, at_once: bool = false) -> void:
	var to: Vector3 = point - global_position
	if Vector2(to.x, to.z).length_squared() > 0.001:
		_yaw = atan2(-to.x, -to.z)
	if at_once:
		rotation.y = _yaw


## A random marker from the group. Given a player, prefers one they can't see.
func find_point(group: StringName, unseen_by: Player = null) -> Vector3:
	var hidden: Array[Vector3] = []
	var all: Array[Vector3] = []
	for node: Node in get_tree().get_nodes_in_group(group):
		var point: Vector3 = (node as Node3D).global_position
		all.append(point)
		if unseen_by != null and not unseen_by.sees_point(point + Vector3.UP, 0.6):
			hidden.append(point)
	if all.is_empty():
		push_warning("No markers in group %s" % group)
		return global_position
	return (all if hidden.is_empty() else hidden).pick_random() as Vector3


func get_eye_point() -> Vector3:
	return global_position + Vector3.UP * maxf(data.appearance.height * 0.7, 0.4)


func set_visibility(to_eye: bool, to_camera: bool) -> void:
	visible_to_eye = to_eye
	visible_to_camera = to_camera
	visual.set_visibility(to_eye, to_camera)
	var monitor: Node3D = get_tree().get_first_node_in_group(&"cctv_monitor") as Node3D
	if not to_eye and monitor != null:
		sounds.play_from(monitor)


func set_waiting(waiting: bool) -> void:
	is_waiting = waiting
	interactable.can_interact = waiting
	interactable.prompt_text = ""


## Keeps its face in front of the player's, closing in.
func _loom(progress: float, player: Player) -> void:
	var eye: Vector3 = player.camera.global_position
	var ahead: Vector3 = -player.camera.global_basis.z
	face(global_position + Vector3(-ahead.x, 0.0, -ahead.z), true)
	global_position += eye + ahead * lerpf(0.95, 0.5, ease(progress, 0.3)) - visual.get_face()


func _stop_abilities() -> void:
	for ability: EntityAbility in abilities:
		ability.stop(self)
	abilities.clear()
