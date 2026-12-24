class_name EntityBehaviour
extends Resource
## Base movement pattern. Duplicated per encounter, so subclasses may keep state.

## Group of Marker3D nodes the entity can appear at.
@export var spawn_group: StringName = &"spawn_aisle"
@export var speed: float = 1.4


func enter(_entity: Entity) -> void:
	pass


func tick(_entity: Entity, _player: Player, _delta: float, _dangerous: bool) -> void:
	pass


## True when touching the player counts as an attack.
func attacks_on_contact() -> bool:
	return false


## Must end with the entity freed.
func leave(entity: Entity) -> void:
	entity.fade_out()
