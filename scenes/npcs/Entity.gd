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

var data: EntityData
var behaviour: EntityBehaviour
var abilities: Array[EntityAbility] = []
var is_waiting: bool = false
## Held in place while the player is responding correctly.
var is_repelled: bool = false
var visible_to_eye: bool = true
var visible_to_camera: bool = true

var _speed_scale: float = 1.0
var _path: PackedVector3Array = []
var _speed: float = 1.0
var _is_leaving: bool = false
var _pace: float = 0.0
var _yaw: float = 0.0

@onready var visual: EntityVisual = $Visual
@onready var sounds: EntitySounds = $Sounds
@onready var interactable: Interactable = $Interactable


func setup(planned: PlannedEncounter) -> void:
	data = planned.entity
	_speed_scale = planned.intensity if not data.is_customer() else 1.0
	behaviour = data.behaviour.duplicate() as EntityBehaviour
	for ability: EntityAbility in data.abilities:
		abilities.append(ability.duplicate() as EntityAbility)


func _ready() -> void:
	visual.build(data.appearance)
	sounds.setup(data, visual.body_name)
	interactable.can_interact = false
	interactable.interacted.connect(
		func(_player: Node3D) -> void: EventBus.player_action.emit(Responses.SERVE, self)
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
	face(_path[0])
	# Nobody walks sideways into a turn, or stops dead from full speed.
	var facing: float = maxf((-global_basis.z).dot(ahead.normalized()), 0.15)
	var top_speed: float = _speed * _speed_scale * facing
	if _path.size() == 1:
		top_speed = minf(top_speed, ahead.length() * 2.5 + 0.3)
	_pace = top_speed if top_speed < _pace else move_toward(_pace, top_speed, ACCELERATION * delta)
	visual.walk_speed = _pace
	sounds.add_distance(_pace * delta)
	for door: Node in get_tree().get_nodes_in_group(Door.GROUP):
		(door as Door).open_for(global_position, global_position + ahead.limit_length(DOOR_REACH))
	global_position = global_position.move_toward(_path[0], _pace * delta)
	if global_position.distance_to(_path[0]) < 0.05:
		_path.remove_at(0)
		if _path.is_empty():
			visual.is_walking = false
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
	var grid: NavGrid = get_tree().get_first_node_in_group(&"nav_grid") as NavGrid
	_path = grid.find_path(global_position, target) if grid != null else PackedVector3Array()
	_speed = speed
	visual.is_walking = not _path.is_empty()


func stop() -> void:
	_path.clear()
	visual.is_walking = false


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
