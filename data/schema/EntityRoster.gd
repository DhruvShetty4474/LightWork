class_name EntityRoster
extends Resource
## Which entities may appear. Edit data/entity_roster.tres in the Inspector.

const PATH: String = "res://data/entity_roster.tres"

## Entity id to on or off. An entity that isn't listed is on.
@export var enabled: Dictionary[StringName, bool] = {}


func allows(entity: EntityData) -> bool:
	return enabled.get(entity.id, true)
