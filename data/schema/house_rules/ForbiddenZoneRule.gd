class_name ForbiddenZoneRule
extends HouseRule
## For part of one random hour an OccupiedZone belongs to something else.

@export var zone_group: StringName = &"storage_zone"
@export var duration_minutes: int = 30
## Who is using it.
@export var occupant: EntityData

var _hour: int = 3
var _is_occupied: bool = false


func prepare(rng: RandomNumberGenerator) -> void:
	_hour = rng.randi_range(1, 5)


func get_text() -> String:
	return text.format({"from": "%d:00" % _hour, "to": "%d:%02d" % [_hour, duration_minutes]})


func check(total_minutes: int) -> void:
	var start: int = _hour * 60
	var should_be: bool = total_minutes >= start and total_minutes < start + duration_minutes
	if should_be != _is_occupied:
		_is_occupied = should_be
		EventBus.zone_occupied.emit(self, _is_occupied)
