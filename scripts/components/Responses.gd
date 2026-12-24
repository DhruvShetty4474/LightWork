class_name Responses
## Every way a player can respond to an entity.
## Instant responses arrive as EventBus.player_action; held ones are polled.

const SERVE: StringName = &"serve"
const REFUSE: StringName = &"refuse"
const RING_BELL: StringName = &"ring_bell"
const REPORT: StringName = &"report"
const BREAKER: StringName = &"breaker"
const IGNORE: StringName = &"ignore"
const SHINE: StringName = &"shine"
const WATCH: StringName = &"watch"
const LOOK_AWAY: StringName = &"look_away"
const STAND_STILL: StringName = &"stand_still"
const MOVING: StringName = &"moving"
const DARKNESS: StringName = &"darkness"
const AT_COUNTER: StringName = &"at_counter"

const INSTANT: Array[StringName] = [SERVE, REFUSE, RING_BELL, REPORT, BREAKER]
const HELD: Array[StringName] = [
	SHINE, WATCH, LOOK_AWAY, STAND_STILL, MOVING, DARKNESS, AT_COUNTER
]


static func are_opposed(a: StringName, b: StringName) -> bool:
	var pair: Array[StringName] = [a, b]
	return pair.has(LOOK_AWAY) and (pair.has(WATCH) or pair.has(SHINE)) \
		or pair.has(DARKNESS) and pair.has(SHINE)


static func is_held(id: StringName, player: Player, entity: Entity) -> bool:
	match id:
		SHINE:
			return player.is_shining_on(entity)
		WATCH:
			return player.sees(entity, 0.85)
		LOOK_AWAY:
			return not player.sees(entity, 0.6)
		STAND_STILL:
			return not player.is_moving()
		MOVING:
			return player.is_moving()
		DARKNESS:
			return not player.flashlight.visible and not player.is_moving()
		AT_COUNTER:
			var zone: Area3D = player.get_tree().get_first_node_in_group(&"counter_zone") as Area3D
			return zone != null and zone.overlaps_body(player)
	return false
