class_name ForbiddenZoneRule
extends HouseRule
## Keeps the player out of an Area3D for part of one random hour.

@export var zone_group: StringName = &"backroom_zone"
@export var duration_minutes: int = 15

var _hour: int = 3
var _broken: bool = false


func prepare(rng: RandomNumberGenerator) -> void:
	_hour = rng.randi_range(1, 5)


func get_text() -> String:
	return text.format({"from": "%d:00" % _hour, "to": "%d:%02d" % [_hour, duration_minutes]})


func check(total_minutes: int, tree: SceneTree) -> void:
	var start: int = _hour * 60
	if _broken or total_minutes < start or total_minutes >= start + duration_minutes:
		return
	var zone: Area3D = tree.get_first_node_in_group(zone_group) as Area3D
	if zone != null and zone.has_overlapping_bodies():
		_broken = true
		break_rule()
