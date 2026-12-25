class_name EncounterDirector
extends Node3D
## Plays the session plan: spawns entities on time and applies what happens.

const ENTITY_SCENE: PackedScene = preload("res://scenes/npcs/Entity.tscn")
const HUMAN_PAY: int = 4
const HANDLED_PAY: int = 15

var active: Array[Encounter] = []

var _pending: Array[PlannedEncounter] = []


func _ready() -> void:
	EventBus.shift_started.connect(_on_shift_started)
	EventBus.shift_ended.connect(_on_shift_ended)
	EventBus.clock_changed.connect(_on_clock_changed)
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


## One customer and one haunting at a time, and never two with clashing instructions.
func _can_start(planned: PlannedEncounter) -> bool:
	for encounter: Encounter in active:
		if encounter.get_data().is_customer() == planned.entity.is_customer():
			return false
		if encounter.planned.variant.conflicts_with(planned.variant):
			return false
	return true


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
		if _can_start(planned):
			_pending.erase(planned)
			start_encounter(planned)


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
	var data: EntityData = encounter.get_data()
	_send_away(encounter)
	ShiftManager.end_anomaly(data.id)
	if data.is_human():
		if encounter.outcome == Encounter.Outcome.HANDLED:
			ShiftManager.add_pay(HUMAN_PAY)
		elif encounter.outcome == Encounter.Outcome.LEFT:
			EventBus.message_shown.emit("The customer gives up and leaves.")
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


func _describe_failure(encounter: Encounter) -> String:
	if encounter.outcome == Encounter.Outcome.VIOLATED:
		return "You did what the book said not to."
	if not encounter.is_noticed:
		return "Something was here tonight, and you never saw it."
	return "You were too slow. It got what it came for."
