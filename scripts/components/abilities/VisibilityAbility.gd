class_name VisibilityAbility
extends EntityAbility
## Hides the entity from either the player's eyes or the security cameras.

@export var visible_to_eye: bool = true
@export var visible_to_camera: bool = true


func start(entity: Entity) -> void:
	entity.set_visibility(visible_to_eye, visible_to_camera)
