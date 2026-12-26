class_name ChoreList
extends Node
## Tonight's to-do list: what is on it, how far along it is, and what it pays.

const GROUP: StringName = &"chore_list"
const UNDONE_COST: int = 5
const ALL_DONE_BONUS: int = 25
## Where the evening shift left something on the floor.
const MESS_GROUP: StringName = &"mess_spot"

## Every chore on the list, in order.
var chores: Array[ChoreData] = []

var _done: Dictionary[StringName, int] = {}
var _needed: Dictionary[StringName, int] = {}
var _paid: Dictionary[StringName, bool] = {}


func _ready() -> void:
	add_to_group(GROUP)
	EventBus.shift_started.connect(_on_shift_started)
	EventBus.chore_progressed.connect(_on_progressed)
	EventBus.shelf_restocked.connect(func(units: int) -> void: _count_kind(ChoreData.Kind.RESTOCK, units))
	EventBus.chore_completed.connect(_on_chore_completed)
	EventBus.hour_changed.connect(_on_hour_changed)


static func find(tree: SceneTree) -> ChoreList:
	return tree.get_first_node_in_group(GROUP) as ChoreList


func has_chore(id: StringName) -> bool:
	return _needed.has(id)


func get_done(id: StringName) -> int:
	return mini(_done.get(id, 0), get_needed(id))


func get_needed(id: StringName) -> int:
	return _needed.get(id, 0)


func is_done(id: StringName) -> bool:
	return has_chore(id) and get_done(id) >= get_needed(id)


func count_left() -> int:
	return chores.filter(func(chore: ChoreData) -> bool: return not is_done(chore.id)).size()


func get_spots(id: StringName) -> Array[ChoreSpot]:
	var spots: Array[ChoreSpot] = []
	for node: Node in get_tree().get_nodes_in_group(ChoreSpot.GROUP):
		if (node as ChoreSpot).chore_id == id:
			spots.append(node as ChoreSpot)
	return spots


func _on_shift_started() -> void:
	chores = ShiftManager.plan.chores.duplicate()
	_done.clear()
	_needed.clear()
	_paid.clear()
	for node: Node in get_tree().get_nodes_in_group(ChoreSpot.GROUP):
		(node as ChoreSpot).prepare(false)
	for chore: ChoreData in chores:
		_done[chore.id] = 0
		_needed[chore.id] = chore.amount
		if chore.kind == ChoreData.Kind.SPOTS:
			_needed[chore.id] = 0
			for spot: ChoreSpot in get_spots(chore.id):
				spot.prepare(true)
				_needed[chore.id] += spot.steps
		elif chore.kind == ChoreData.Kind.SPILLS:
			_make_mess(chore.amount)
	EventBus.chores_changed.emit()


func _make_mess(amount: int) -> void:
	# The floor only exists after the first physics frames.
	await get_tree().physics_frame
	await get_tree().physics_frame
	var places: Array[Node] = get_tree().get_nodes_in_group(MESS_GROUP)
	places.shuffle()
	for i: int in mini(amount, places.size()):
		Spill.make(get_tree().current_scene, (places[i] as Node3D).global_position)


func _count_kind(kind: ChoreData.Kind, units: int) -> void:
	for chore: ChoreData in chores:
		if chore.kind == kind:
			_on_progressed(chore.id, units)


func _on_progressed(id: StringName, units: int) -> void:
	if not ShiftManager.is_running or not _needed.has(id):
		return
	_done[id] = clampi(_done[id] + units, 0, _needed[id])
	if is_done(id) and not _paid.has(id):
		# Paid once, however often it comes undone.
		_paid[id] = true
		for chore: ChoreData in chores:
			if chore.id == id:
				EventBus.message_shown.emit("%s: done.  +$%d" % [chore.title, chore.pay])
				EventBus.chore_completed.emit(id, chore.pay)
	EventBus.chores_changed.emit()


## Spills and cartons already announce themselves.
func _on_chore_completed(id: StringName, _pay: int) -> void:
	if id == &"spill":
		_count_kind(ChoreData.Kind.SPILLS, 1)
	elif id == &"rubbish":
		_count_kind(ChoreData.Kind.CARTONS, 1)


## The morning shift goes through the list just before the pay is worked out.
func _on_hour_changed(hour: int) -> void:
	if hour < ShiftManager.shift.end_hour or chores.is_empty():
		return
	var left: int = count_left()
	ShiftManager.add_pay(ALL_DONE_BONUS if left == 0 else -UNDONE_COST * left)
