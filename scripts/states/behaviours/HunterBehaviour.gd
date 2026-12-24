class_name HunterBehaviour
extends EntityBehaviour
## Wanders the store, then hunts the player once dangerous.

const REPATH_SECONDS: float = 0.5

@export var hunt_speed: float = 2.4
@export var wander_group: StringName = &"spawn_aisle"

var _repath: float = 0.0


func tick(entity: Entity, player: Player, delta: float, dangerous: bool) -> void:
	_repath -= delta
	if dangerous:
		if _repath <= 0.0:
			_repath = REPATH_SECONDS
			entity.move_to(player.global_position, hunt_speed)
	elif not entity.is_moving():
		entity.move_to(entity.find_point(wander_group), speed)


func attacks_on_contact() -> bool:
	return true
