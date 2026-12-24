class_name StalkerBehaviour
extends EntityBehaviour
## Freezes while it is being looked at and closes in when it isn't.

const REPATH_SECONDS: float = 0.5

var _repath: float = 0.0


func tick(entity: Entity, player: Player, delta: float, dangerous: bool) -> void:
	if not dangerous or player.sees(entity, 0.6):
		entity.stop()
		return
	_repath -= delta
	if _repath <= 0.0:
		_repath = REPATH_SECONDS
		entity.move_to(player.global_position, speed)


func attacks_on_contact() -> bool:
	return true
