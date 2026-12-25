class_name DoorAbility
extends EntityAbility
## Opens and slams doors, of rooms and of fridges, without going near them.

@export var min_gap: float = 6.0
@export var max_gap: float = 13.0
@export var limit: int = 5
@export var reach: float = 9.0
## Written in the diary.
@export var what: String = "Doors open for it by themselves."

var _wait: float = 0.0
var _done: int = 0


func start(_entity: Entity) -> void:
	_wait = randf_range(min_gap, max_gap) * 0.5


func tick(entity: Entity, _player: Player, delta: float) -> void:
	if _done >= limit:
		return
	_wait -= delta * maxf(ShiftManager.shift.meddling, 0.0)
	if _wait > 0.0:
		return
	_wait = randf_range(min_gap, max_gap)
	var near: Array[Door] = []
	for node: Node in entity.get_tree().get_nodes_in_group(Door.GROUP) + entity.get_tree().get_nodes_in_group(Door.CASE_GROUP):
		if (node as Door).get_doorway().distance_to(entity.global_position) < reach:
			near.append(node as Door)
	if near.is_empty():
		return
	var door: Door = near.pick_random() as Door
	if door.is_open:
		door.close()
	else:
		door.open()
	_done += 1
	EventBus.entity_meddled.emit(entity.data, what, null)
