class_name HunterBehaviour
extends EntityBehaviour
## Wanders the store, then hunts the player once dangerous.

const REPATH_SECONDS: float = 0.5

@export var hunt_speed: float = 2.4
@export var wander_group: StringName = &"spawn_aisle"
## Walks the same round forever, in marker order, like a recording of itself.
@export var repeats_route: bool = false
## Stands motionless at each place it wanders to.
@export var pause_seconds: float = 0.0
## Stops dead and stares for this long before it hunts.
@export var stare_seconds: float = 0.0
## Hunts in rushes this long, with rests in between. 0 never stops.
@export var rush_seconds: float = 0.0
@export var rest_seconds: float = 0.0

var _repath: float = 0.0
var _leg: int = -1
var _pause: float = 0.0
var _hunted: float = 0.0


func tick(entity: Entity, player: Player, delta: float, dangerous: bool) -> void:
	_repath -= delta
	if dangerous:
		_hunt(entity, player, delta)
		return
	if entity.is_moving():
		return
	_pause -= delta
	if _pause > 0.0:
		return
	_pause = pause_seconds * randf_range(0.6, 1.4)
	entity.move_to(_next_stop(entity), speed)


func attacks_on_contact() -> bool:
	return true


func _hunt(entity: Entity, player: Player, delta: float) -> void:
	_hunted += delta
	var is_resting: bool = (
		rush_seconds > 0.0
		and fposmod(_hunted - stare_seconds, rush_seconds + rest_seconds) > rush_seconds
	)
	if _hunted < stare_seconds or is_resting:
		entity.stop()
		entity.face(player.global_position)
		_repath = 0.0
	elif _repath <= 0.0:
		_repath = REPATH_SECONDS
		entity.move_to(player.global_position, hunt_speed)


func _next_stop(entity: Entity) -> Vector3:
	if not repeats_route:
		return entity.find_point(wander_group)
	var stops: Array[Node] = entity.get_tree().get_nodes_in_group(wander_group)
	_leg = (_leg + 1) % stops.size()
	return (stops[_leg] as Node3D).global_position
