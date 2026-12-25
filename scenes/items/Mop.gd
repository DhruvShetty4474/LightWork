class_name Mop
extends Carryable
## Kept in the hall. The only quick way to deal with a spill.


func get_label() -> String:
	return "mop"


func get_size() -> Vector3:
	return Vector3(0.2, 1.3, 0.12)


func get_sound() -> StringName:
	return &"small"
