class_name EntityAbility
extends Resource
## Base special power. Duplicated per encounter. stop() must undo start().


func start(_entity: Entity) -> void:
	pass


func tick(_entity: Entity, _player: Player, _delta: float) -> void:
	pass


func stop(_entity: Entity) -> void:
	pass
