class_name TeleportAbility
extends EntityAbility
## Relocates whenever it goes unseen for a while.

@export var interval: float = 6.0
@export var point_group: StringName = &"spawn_aisle"

var _unseen: float = 0.0


func tick(entity: Entity, player: Player, delta: float) -> void:
	_unseen = 0.0 if player.sees(entity, 0.6) else _unseen + delta
	if _unseen >= interval:
		_unseen = 0.0
		entity.teleport(entity.find_point(point_group, player))
