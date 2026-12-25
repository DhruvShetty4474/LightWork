class_name DisturbanceAbility
extends EntityAbility
## Disrupts something in the store for as long as the entity is around.

## lights, blackout, cameras, flashlight or slow
@export var kind: StringName = &"lights"


func start(_entity: Entity) -> void:
	ShiftManager.set_disturbance(kind, true)


func stop(_entity: Entity) -> void:
	ShiftManager.set_disturbance(kind, false)
