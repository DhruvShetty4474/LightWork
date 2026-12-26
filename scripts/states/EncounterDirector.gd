class_name EncounterDirector
extends Node3D
## Plays the session plan: spawns entities on time and applies what happens.

const ENTITY_SCENE: PackedScene = preload("res://scenes/npcs/Entity.tscn")
const HUMAN_PAY: int = 4
const HANDLED_PAY: int = 15
const EMPTY_HANDED_COST: int = 2

var active: Array[Encounter] = []

var _pending: Array[PlannedEncounter] = []


func _ready() -> void:
	EventBus.shift_started.connect(_on_shift_started)
	EventBus.shift_ended.connect(_on_shift_ended)
	EventBus.clock_changed.connect(_on_clock_changed)
	EventBus.hour_changed.connect(_on_hour_changed)
	EventBus.player_action.connect(_on_player_action)


func _physics_process(delta: float) -> void:
	for encounter: Encounter in active.duplicate():
		encounter.tick(delta)


func start_encounter(planned: PlannedEncounter) -> Encounter:
	var player: Player = get_tree().get_first_node_in_group(&"player") as Player
	var monitor: CCTVMonitor = get_tree().get_first_node_in_group(&"cctv_monitor") as CCTVMonitor
	var entity: Entity = ENTITY_SCENE.instantiate() as Entity
	entity.setup(planned)
	add_child(entity)
	entity.appear(player)
	var encounter: Encounter = Encounter.new(planned, entity, player, monitor)
	encounter.finished.connect(_on_encounter_finished)
	active.append(encounter)
	if not planned.entity.is_customer():
		ShiftManager.start_anomaly(planned.entity.id)
	return encounter


## Never too many at once, and never a customer and a haunting with clashing instructions.
## Customers can't clash with each other: only the one at the till is being dealt with.
func _can_start(planned: PlannedEncounter) -> bool:
	var is_customer: bool = planned.entity.is_customer()
	# They haunt the station. The woods have their own ways.
	var player: Node3D = get_tree().get_first_node_in_group(&"player") as Node3D
	if not is_customer and Forest.is_in_woods(player.global_position):
		return false
	var alike: int = 0
	for encounter: Encounter in active:
		if encounter.get_data().is_customer() == is_customer:
			alike += 1
			if not planned.entity.is_human() and encounter.get_data() == planned.entity:
				return false
		elif encounter.planned.variant.conflicts_with(planned.variant):
			return false
	var shift: ShiftData = ShiftManager.shift
	return alike < (shift.max_customers_inside if is_customer else shift.max_active_hauntings)


func _on_shift_started() -> void:
	_pending = ShiftManager.plan.encounters.duplicate()
	for rule: HouseRule in ShiftManager.plan.house_rules:
		rule.begin()


func _on_shift_ended(_survived: bool) -> void:
	_pending.clear()
	for encounter: Encounter in active:
		encounter.entity.leave()
	active.clear()


func _on_clock_changed(hour: int, minute: int) -> void:
	var now: int = hour * 60 + minute
	if not ShiftManager.is_running:
		return
	for rule: HouseRule in ShiftManager.plan.house_rules:
		rule.check(now)
	for planned: PlannedEncounter in _pending.duplicate():
		if planned.minute > now:
			break
		if Settings.hourly_ghost and not planned.is_hourly and planned.entity.category == EntityData.Category.GHOST:
			_pending.erase(planned)
			continue
		if _can_start(planned):
			_pending.erase(planned)
			start_encounter(planned)


## The clock moves right after this, and starts it as soon as nothing else is in the way.
func _on_hour_changed(hour: int) -> void:
	if not Settings.hourly_ghost or not ShiftManager.is_running or hour >= ShiftManager.shift.end_hour:
		return
	if _pending.any(func(planned: PlannedEncounter) -> bool: return planned.is_hourly):
		return
	var ghost: EntityData = _pick_hourly_ghost(hour)
	if ghost == null:
		return
	var plan: SessionPlan = ShiftManager.plan
	var planned: PlannedEncounter = PlannedEncounter.new(ghost, plan.variants[ghost.id], hour * ShiftManager.MINUTES_PER_HOUR)
	planned.intensity = randf_range(plan.shift.min_intensity, plan.shift.max_intensity)
	planned.is_hourly = true
	_pending.push_front(planned)


## Only ghosts in tonight's Rule Book, and those that keep these hours before the rest.
func _pick_hourly_ghost(hour: int) -> EntityData:
	var ghosts: Array[EntityData] = ShiftManager.plan.lineup.filter(
		func(entity: EntityData) -> bool: return entity.category == EntityData.Category.GHOST
	)
	var on_time: Array[EntityData] = ghosts.filter(
		func(entity: EntityData) -> bool: return hour >= entity.earliest_hour and hour < entity.latest_hour
	)
	if not on_time.is_empty():
		ghosts = on_time
	return null if ghosts.is_empty() else ghosts.pick_random() as EntityData


func _on_player_action(action: StringName, target: Node) -> void:
	if not ShiftManager.is_running:
		return
	var was_useful: bool = false
	for encounter: Encounter in active.duplicate():
		var data: EntityData = encounter.get_data()
		if encounter.handle_action(action, target):
			was_useful = was_useful or not data.is_human() or action == Responses.SERVE
			if action == Responses.REPORT:
				ShiftManager.report_anomaly(data.id)
	if not was_useful:
		EventBus.action_wasted.emit(action)


func _on_encounter_finished(encounter: Encounter) -> void:
	active.erase(encounter)
	if encounter.get_data().is_customer():
		Checkout.find(get_tree()).finish(encounter.entity, encounter.last_action == Responses.SERVE)
	var data: EntityData = encounter.get_data()
	_send_away(encounter)
	ShiftManager.end_anomaly(data.id)
	if data.is_human():
		if encounter.outcome == Encounter.Outcome.HANDLED:
			ShiftManager.add_pay(HUMAN_PAY)
		elif encounter.outcome == Encounter.Outcome.LEFT:
			_explain_leaving(encounter.entity)
		return
	EventBus.encounter_ended.emit(encounter)
	match encounter.outcome:
		Encounter.Outcome.HANDLED:
			ShiftManager.add_pay(HANDLED_PAY)
			EventBus.message_shown.emit("It's gone. For now.")
		Encounter.Outcome.VIOLATED, Encounter.Outcome.ATTACKED:
			EventBus.player_hurt.emit()
			EventBus.message_shown.emit(_describe_failure(encounter))
			EventBus.rule_violated.emit(data.id)


func _send_away(encounter: Encounter) -> void:
	var entity: Entity = encounter.entity
	var has_failed: bool = encounter.outcome in [Encounter.Outcome.VIOLATED, Encounter.Outcome.ATTACKED]
	if has_failed and not encounter.get_data().is_human():
		entity.attack(get_tree().get_first_node_in_group(&"player") as Player)
		return
	if encounter.get_data().is_customer():
		# Aliens answer exactly as a person would.
		if encounter.last_action == Responses.SERVE:
			entity.visual.reach()
			entity.sounds.thank()
		elif encounter.last_action == Responses.REFUSE:
			entity.sounds.complain()
		else:
			entity.sounds.give_up()
	entity.leave()


func _explain_leaving(customer: Entity) -> void:
	if customer.gave_up_because == &"nothing":
		ShiftManager.add_pay(-EMPTY_HANDED_COST)
		EventBus.message_shown.emit("They couldn't find anything. The shelves need filling.  -$%d" % EMPTY_HANDED_COST)
	elif customer.gave_up_because == &"queue":
		EventBus.message_shown.emit("Somebody in the queue has had enough.")
	else:
		EventBus.message_shown.emit("The customer gives up and leaves.")


func _describe_failure(encounter: Encounter) -> String:
	if encounter.outcome == Encounter.Outcome.VIOLATED:
		return "You did what the book said not to."
	if not encounter.is_noticed:
		return "Something was here tonight, and you never saw it."
	return "You were too slow. It got what it came for."
