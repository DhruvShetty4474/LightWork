extends TestSuite
## One whole night at high speed, with a clerk who does some of the work. Difficulty and seed come
## from the command line: night.tscn -- hard 7

const SPEED: float = 12.0
const REAL_SECONDS: float = 170.0

var _results: Dictionary[String, int] = {}


func run() -> void:
	var arguments: PackedStringArray = OS.get_cmdline_user_args()
	var level: String = arguments[0] if arguments.size() > 0 else "normal"
	var night_seed: int = int(arguments[1]) if arguments.size() > 1 else 3
	speed_up(SPEED)
	(store.get_node("Atmosphere") as Node).set_process(true)
	ShiftManager.set_process(true)
	(store.get_node("Chores/ScenarioDirector") as Node).set_process(true)
	var shift: ShiftData = (load("res://data/shifts/%s.tres" % level) as ShiftData).duplicate() as ShiftData
	shift.max_strikes = 99
	EventBus.encounter_ended.connect(func(encounter: Encounter) -> void: _count("%s %s" % [encounter.get_data().id, Encounter.Outcome.keys()[encounter.outcome]]))
	EventBus.sale_completed.connect(func(_total: int) -> void: _count("sales"))
	EventBus.entity_meddled.connect(func(_entity: EntityData, _what: String, _product: ProductData) -> void: _count("tricks"))
	# With "real" it is a night as the game plays it. Otherwise everybody in data/entities may come.
	var is_real: bool = arguments.has("real")
	ShiftManager.start_shift(shift, SessionGenerator.generate(shift, night_seed, null, not is_real))
	EventBus.caught.connect(func(_seconds: float) -> void: _count("caught"))
	if is_real:
		check(ShiftManager.plan.encounters.all(func(visit: PlannedEncounter) -> bool: return visit.entity.is_human()), "only people come in")
		check(not ShiftManager.plan.hunts.is_empty(), "something is out there")
	var began: int = Time.get_ticks_msec()
	var planned: int = ShiftManager.plan.encounters.size()
	while ShiftManager.is_running and Time.get_ticks_msec() - began < REAL_SECONDS * 1000.0:
		await get_tree().process_frame
		_work()
	check(not ShiftManager.is_running, "the %s night ends (got to %d:%02d)" % [level, ShiftManager.hour, ShiftManager.minute])
	check(director._pending.size() <= ceili(planned * 0.35), "most visits happen: %d of %d left over" % [director._pending.size(), planned])
	var people: int = ShiftManager.plan.encounters.filter(func(visit: PlannedEncounter) -> bool: return visit.entity.is_human()).size()
	check(people == 0 or _results.get("sales", 0) > 0, "something is sold to %d people" % people)
	await wait(5.0)
	for node: Node in get_tree().get_nodes_in_group(Carryable.GROUP):
		check((node as Node3D).global_position.y > -0.5, "%s hasn't fallen out of the world" % (node as Carryable).get_label())
	print("%s %d: paid $%d, %d strikes, %d spills, %s" % [
		level, night_seed, ShiftManager.paycheck, ShiftManager.strikes, get_tree().get_nodes_in_group(Spill.GROUP).size(), _results
	])


func _count(what: String) -> void:
	_results[what] = _results.get(what, 0) + 1


## Rings everything up, takes the money and hands over the bag.
func _work() -> void:
	if checkout.customer == null:
		return
	match checkout.state:
		Checkout.State.AWAITING_GOODS, Checkout.State.SCANNING:
			if not checkout._waiting.is_empty():
				checkout._scan(checkout._waiting[0])
		Checkout.State.PAYMENT_PENDING, Checkout.State.ERROR:
			if checkout.cash.visible:
				checkout._take_cash()
			else:
				checkout._charge_card()
		Checkout.State.PROCESSING:
			var due: int = checkout.tendered - checkout.total - checkout.change
			if checkout.tendered > 0 and due > 0:
				checkout._count_change(10 if due >= 10 else 5 if due >= 5 else 1)
			elif checkout.tendered > 0:
				checkout.serve(checkout.customer)
		Checkout.State.COMPLETED:
			checkout.serve(checkout.customer)
