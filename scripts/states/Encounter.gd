class_name Encounter
extends RefCounted
## Runs one entity's visit: noticing it, judging the player's response, and the outcome.

signal finished(encounter: Encounter)

enum Outcome { NONE, HANDLED, VIOLATED, ATTACKED, LEFT }

## Time to react after noticing before held mistakes and contact count.
const REACTION_SECONDS: float = 2.5
const MISTAKE_SECONDS: float = 1.5
## An entity nobody has noticed turns dangerous anyway after this long.
const UNNOTICED_SECONDS: float = 25.0
## Patience won back each time the clerk gets on with it.
const ATTENTION_SECONDS: float = 7.0
const CONTACT_DISTANCE: float = 1.1
const CLOSE_DISTANCE: float = 4.5

var planned: PlannedEncounter
var entity: Entity
var outcome: Outcome = Outcome.NONE
var is_noticed: bool = false
var is_dangerous: bool = false
## The instant response that ended it, if one did.
var last_action: StringName = &""

var _player: Player
var _monitor: CCTVMonitor
var _age: float = 0.0
var _notice_age: float = 0.0
var _held: float = 0.0
var _close: float = 0.0
var _mistakes: Dictionary[StringName, float] = {}
var _observed: Array[StringName] = []


func _init(p_planned: PlannedEncounter, p_entity: Entity, player: Player, monitor: CCTVMonitor) -> void:
	planned = p_planned
	entity = p_entity
	_player = player
	_monitor = monitor


func get_data() -> EntityData:
	return planned.entity


func tick(delta: float) -> void:
	if outcome != Outcome.NONE:
		return
	# Nobody can notice anything in the store from out in the woods.
	if is_noticed or not Forest.is_in_woods(_player.global_position):
		_age += delta
	entity.tick(_player, delta, is_dangerous)
	if entity.gave_up_because != &"":
		_finish(Outcome.LEFT)
		return
	if entity.was_attended():
		_notice_age = maxf(_notice_age - ATTENTION_SECONDS, 0.0)
	_update_observations(delta)
	if is_noticed:
		_notice_age += delta
		_judge_held_responses(delta)
	if outcome == Outcome.NONE:
		_update_danger()


## Returns true if this encounter cared about the action.
func handle_action(action: StringName, target: Node) -> bool:
	if outcome != Outcome.NONE or not is_noticed or (target != null and target != entity):
		return false
	last_action = action
	if action == planned.variant.correct:
		_finish(Outcome.HANDLED)
		return true
	if planned.variant.forbidden.has(action):
		_finish(Outcome.VIOLATED)
		return true
	return false


## People wait as long as their nature lets them. Other things keep their own time.
func get_patience() -> float:
	return entity.profile.patience if get_data().is_human() else get_data().patience


func get_observed() -> Array[StringName]:
	return _observed


func _update_observations(delta: float) -> void:
	var data: EntityData = get_data()
	var in_view: bool = _player.sees(entity, 0.6)
	var on_camera: bool = _monitor != null and _monitor.is_player_watching(_player, entity)
	if not is_noticed:
		if data.is_customer():
			is_noticed = entity.is_waiting
		else:
			is_noticed = data.noticed_at_once or in_view or (on_camera and entity.visible_to_camera)
	if in_view or data.noticed_at_once:
		_observe(&"seen")
	if on_camera:
		_observe(&"camera")
	if _player.is_shining_on(entity):
		_observe(&"lit")
	if in_view and _player.global_position.distance_to(entity.global_position) < CLOSE_DISTANCE:
		_close += delta
		if _close > 2.0:
			_observe(&"close")
	if is_dangerous and (in_view or data.noticed_at_once):
		_observe(&"dangerous")


func _judge_held_responses(delta: float) -> void:
	var variant: EntityVariant = planned.variant
	var is_mistaken: bool = false
	for mistake: StringName in variant.forbidden:
		if not Responses.HELD.has(mistake):
			continue
		if not Responses.is_held(mistake, _player, entity):
			_mistakes[mistake] = 0.0
			continue
		is_mistaken = true
		if _notice_age < REACTION_SECONDS:
			continue
		_mistakes[mistake] = _mistakes.get(mistake, 0.0) + delta
		if _mistakes[mistake] >= MISTAKE_SECONDS:
			_finish(Outcome.VIOLATED)
			return
	if not Responses.HELD.has(variant.correct):
		return
	# Doing the right thing doesn't count while also doing the wrong one.
	entity.is_repelled = not is_mistaken and Responses.is_held(variant.correct, _player, entity)
	if entity.is_repelled:
		_held += delta
		if _held >= variant.hold_seconds:
			_finish(Outcome.HANDLED)
	else:
		_held = maxf(_held - delta * 0.5, 0.0)


func _update_danger() -> void:
	var data: EntityData = get_data()
	if data.is_customer():
		if is_noticed and _notice_age >= get_patience():
			if planned.variant.correct == Responses.IGNORE:
				_finish(Outcome.HANDLED)
			else:
				_finish(Outcome.LEFT if data.is_human() else Outcome.ATTACKED)
		return
	is_dangerous = _notice_age >= data.danger_delay / planned.intensity or _age >= UNNOTICED_SECONDS
	# Nothing reaches over the counter. It only runs out of patience.
	var can_attack: bool = (
		is_dangerous and _notice_age >= REACTION_SECONDS and not entity.is_repelled
		and not Responses.is_held(Responses.AT_COUNTER, _player, entity)
	)
	if can_attack and entity.behaviour.attacks_on_contact():
		var offset: Vector3 = _player.global_position - entity.global_position
		if Vector2(offset.x, offset.z).length() < CONTACT_DISTANCE:
			_finish(Outcome.ATTACKED)
			return
	if _notice_age >= data.patience:
		_finish(Outcome.ATTACKED)
	elif not is_noticed and _age >= UNNOTICED_SECONDS + data.patience:
		_finish(Outcome.ATTACKED)


func _observe(trigger: StringName) -> void:
	if _observed.has(trigger):
		return
	_observed.append(trigger)
	# Naming a disguised customer in the diary mid-visit would give it away.
	if not get_data().is_customer():
		EventBus.entity_observed.emit(get_data(), trigger)


func _finish(result: Outcome) -> void:
	outcome = result
	finished.emit(self)
