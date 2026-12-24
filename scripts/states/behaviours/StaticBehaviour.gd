class_name StaticBehaviour
extends EntityBehaviour
## Stays where it appeared, facing the player.


func tick(entity: Entity, player: Player, _delta: float, _dangerous: bool) -> void:
	entity.face(player.global_position)
