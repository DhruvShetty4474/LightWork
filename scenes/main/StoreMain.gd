extends Node3D
## Entry point for a night: prepares a random session, then starts the shift.

## One for each difficulty in Settings, easiest first.
@export var shifts: Array[ShiftData] = []
## Set to a fixed number to replay one session while testing. 0 is random.
@export var debug_seed: int = 0


func _ready() -> void:
	EventBus.restart_requested.connect(_on_restart_requested)
	var shift: ShiftData = shifts[clampi(Settings.difficulty, 0, shifts.size() - 1)]
	var seed_value: int = debug_seed if debug_seed != 0 else randi()
	var plan: SessionPlan = SessionGenerator.generate(shift, seed_value, ShiftManager.plan)
	_place_notes(plan)
	ShiftManager.start_shift(shift, plan)


func _place_notes(plan: SessionPlan) -> void:
	var spots: Array[Node] = get_tree().get_nodes_in_group(&"rule_notes")
	for i: int in spots.size():
		if i < plan.notes.size():
			(spots[i] as RuleNote).note = plan.notes[i]
		else:
			spots[i].queue_free()


func _on_restart_requested() -> void:
	get_tree().paused = false
	get_tree().reload_current_scene()
