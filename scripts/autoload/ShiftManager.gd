extends Node
## Owns the shift clock, money, strikes, discovered notes and active anomalies.

const MINUTES_PER_HOUR: int = 60

var shift: ShiftData
var plan: SessionPlan
var is_running: bool = false
var hour: int = 0
var minute: int = 0
var paycheck: int = 0
var debt: int = 0
var strikes: int = 0
var active_anomalies: Array[StringName] = []
var discovered_notes: Array[RuleNoteData] = []

var _disturbances: Dictionary[StringName, int] = {}
var _elapsed_seconds: float = 0.0


func _ready() -> void:
	EventBus.chore_completed.connect(_on_chore_completed)
	EventBus.rule_violated.connect(_on_rule_violated)


func _process(delta: float) -> void:
	if is_running:
		advance_clock(delta)


func start_shift(data: ShiftData, session_plan: SessionPlan) -> void:
	shift = data
	plan = session_plan
	hour = 0
	minute = 0
	paycheck = 0
	debt = data.starting_debt
	strikes = 0
	active_anomalies.clear()
	discovered_notes.clear()
	_disturbances.clear()
	_elapsed_seconds = 0.0
	is_running = true
	EventBus.shift_started.emit()
	EventBus.clock_changed.emit(hour, minute)
	EventBus.money_changed.emit(paycheck, debt)
	EventBus.strikes_changed.emit(strikes, shift.max_strikes)


## Moves the clock forward by real seconds, announcing every hour that passes.
func advance_clock(seconds: float) -> void:
	if not is_running:
		return
	_elapsed_seconds += seconds
	var total: int = int(_elapsed_seconds / shift.seconds_per_hour * MINUTES_PER_HOUR)
	total = mini(total, shift.end_hour * MINUTES_PER_HOUR)
	if total == hour * MINUTES_PER_HOUR + minute:
		return
	var new_hour: int = floori(float(total) / MINUTES_PER_HOUR)
	minute = total % MINUTES_PER_HOUR
	while hour < new_hour and is_running:
		hour += 1
		add_pay(shift.hourly_wage)
		EventBus.hour_changed.emit(hour)
	EventBus.clock_changed.emit(hour, minute)
	if is_running and hour >= shift.end_hour:
		end_shift(true)


func end_shift(survived: bool) -> void:
	if not is_running:
		return
	is_running = false
	if survived:
		debt = maxi(debt - paycheck, 0)
		EventBus.money_changed.emit(paycheck, debt)
	EventBus.shift_ended.emit(survived)


func start_anomaly(anomaly_id: StringName) -> void:
	if is_running and not active_anomalies.has(anomaly_id):
		active_anomalies.append(anomaly_id)
		EventBus.anomaly_started.emit(anomaly_id)


## Returns true when the reported anomaly was really active.
func report_anomaly(anomaly_id: StringName) -> bool:
	var was_correct: bool = active_anomalies.has(anomaly_id)
	active_anomalies.erase(anomaly_id)
	EventBus.anomaly_reported.emit(anomaly_id, was_correct)
	return was_correct


## Ends an anomaly that was dealt with in some other way than a report.
func end_anomaly(anomaly_id: StringName) -> void:
	active_anomalies.erase(anomaly_id)


## Counts overlapping causes, so one ending doesn't cancel another.
func set_disturbance(kind: StringName, is_active: bool) -> void:
	var before: int = _disturbances.get(kind, 0)
	var after: int = maxi(before + (1 if is_active else -1), 0)
	_disturbances[kind] = after
	if (before > 0) != (after > 0):
		EventBus.disturbance_changed.emit(kind, after > 0)


func is_disturbed(kind: StringName) -> bool:
	return _disturbances.get(kind, 0) > 0


func read_note(note: RuleNoteData) -> void:
	if not discovered_notes.has(note):
		discovered_notes.append(note)
		EventBus.note_discovered.emit(note)
	EventBus.note_opened.emit(note)


func add_pay(amount: int) -> void:
	paycheck += amount
	EventBus.money_changed.emit(paycheck, debt)


func _on_chore_completed(_chore_id: StringName, pay: int) -> void:
	if is_running:
		add_pay(pay)


func _on_rule_violated(_rule_id: StringName) -> void:
	if not is_running:
		return
	strikes += 1
	EventBus.strikes_changed.emit(strikes, shift.max_strikes)
	if strikes >= shift.max_strikes:
		end_shift(false)
