class_name Entity
extends AnimatableBody3D
## The physical body of a customer or entity. Encounter decides what it means.

signal arrived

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

@onready var visual: EntityVisual = $Visual
@onready var interactable: Interactable = $Interactable


func setup(planned: PlannedEncounter) -> void:
	data = planned.entity
	_speed_scale = planned.intensity if not data.is_customer() else 1.0
	behaviour = data.behaviour.duplicate() as EntityBehaviour
	for ability: EntityAbility in data.abilities:
		abilities.append(ability.duplicate() as EntityAbility)


func _ready() -> void:
	visual.build(data.appearance)
	interactable.can_interact = false
	interactable.interacted.connect(
		func(_player: Node3D) -> void: EventBus.player_action.emit(Responses.SERVE, self)
	)
	interactable.alt_interacted.connect(
		func(_player: Node3D) -> void: EventBus.player_action.emit(Responses.REFUSE, self)
	)


func _physics_process(delta: float) -> void:
	if _path.is_empty():
		return
	var step: float = _speed * _speed_scale * delta
	face(_path[0])
	for door: Node in get_tree().get_nodes_in_group(Door.GROUP):
		(door as Door).open_for(global_position, _path[mini(2, _path.size() - 1)])
	global_position = global_position.move_toward(_path[0], step)
	if global_position.distance_to(_path[0]) < 0.05:
		_path.remove_at(0)
		if _path.is_empty():
			visual.is_walking = false
			arrived.emit()


func _exit_tree() -> void:
	_stop_abilities()


func appear(player: Player) -> void:
	global_position = find_point(behaviour.spawn_group, player)
	face(player.global_position)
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


func leave() -> void:
	if not _is_leaving:
		_is_leaving = true
		_stop_abilities()
		behaviour.leave(self)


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


func face(point: Vector3) -> void:
	var flat: Vector3 = Vector3(point.x, global_position.y, point.z)
	if global_position.distance_squared_to(flat) > 0.001:
		look_at(flat)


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


func set_waiting(waiting: bool) -> void:
	is_waiting = waiting
	interactable.can_interact = waiting


func _stop_abilities() -> void:
	for ability: EntityAbility in abilities:
		ability.stop(self)
	abilities.clear()
