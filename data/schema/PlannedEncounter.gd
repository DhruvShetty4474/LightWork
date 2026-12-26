class_name PlannedEncounter
extends RefCounted
## One scheduled appearance.

var minute: int
var entity: EntityData
var variant: EntityVariant
## Scales speed and shortens warning time, so repeats differ in danger.
var intensity: float = 1.0
## How it shops, when it does.
var profile: CustomerProfile
## Comes because the clock struck, not because the plan said so.
var is_hourly: bool = false


func _init(p_entity: EntityData, p_variant: EntityVariant, p_minute: int = 0) -> void:
	entity = p_entity
	variant = p_variant
	minute = p_minute
