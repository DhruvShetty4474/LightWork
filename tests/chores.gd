extends TestSuite
## The to-do list, the way through the woods, the safe counter and the things that go wrong on purpose.

const REACH: float = 2.8


func run() -> void:
	speed_up(5.0)
	var list: ChoreList = ChoreList.find(get_tree())
	_put_everything_on_the_list(list)
	check(list.chores.size() > 20, "%d kinds of work" % list.chores.size())
	_check_trails()
	await _check_spots(list)
	await _check_counted(list)
	await _check_scenarios(list)
	await _check_counter()
	_check_pay(list)


func _put_everything_on_the_list(list: ChoreList) -> void:
	ShiftManager.plan.chores = ChoreData.load_all()
	list._on_shift_started()


## Wide enough to walk along, from the yard to every glade.
func _check_trails() -> void:
	var forest: Forest = get_tree().get_first_node_in_group(Forest.GROUP) as Forest
	var shape: CapsuleShape3D = CapsuleShape3D.new()
	shape.radius = 0.35
	shape.height = 1.7
	var query: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
	query.shape = shape
	query.collision_mask = 1 | 8
	var space: PhysicsDirectSpaceState3D = player.get_world_3d().direct_space_state
	for t: int in forest.trails.size():
		var trail: PackedVector2Array = forest.trails[t]
		var blocked: Array[Vector2] = []
		for i: int in trail.size() - 1:
			var steps: int = ceili(trail[i].distance_to(trail[i + 1]) / 0.4)
			for step: int in steps + 1:
				var at: Vector2 = trail[i].lerp(trail[i + 1], float(step) / steps)
				query.transform.origin = Vector3(at.x, 0.95, at.y)
				# The middle of a glade holds whatever it is there for.
				var is_goal: bool = forest.glades.any(func(glade: Vector3) -> bool: return Vector2(glade.x, glade.y).distance_to(at) < 2.6)
				if not is_goal and not space.intersect_shape(query, 1).is_empty():
					blocked.append(at)
		check(blocked.is_empty(), "trail %d is clear: %s" % [t, blocked])
	check(not Forest.is_in_woods(Vector3(-5.7, 0.0, -9.4)) and Forest.is_in_woods(Vector3(-34.0, 0.0, -34.0)), "the woods begin outside the lot")


## Somewhere near each spot the clerk can stand, look at it and use it. Then it is done by hand.
func _check_spots(list: ChoreList) -> void:
	for node: Node in get_tree().get_nodes_in_group(ChoreSpot.GROUP):
		var spot: ChoreSpot = node as ChoreSpot
		check(list.has_chore(spot.chore_id), "%s belongs to a chore" % spot.name)
		check(AudioManager.has_sound(spot.sound), "%s has the sound %s" % [spot.name, spot.sound])
		var is_usable: bool = false
		for distance: float in [1.1, 1.5, 0.8, 1.9]:
			for i: int in 12:
				var way: Vector2 = Vector2.from_angle(i * TAU / 12.0) * distance
				var at: Vector3 = spot.global_position + Vector3(way.x, 0.0, way.y)
				if not _can_stand(at):
					continue
				await stand(Vector3(at.x, _floor(at), at.z), spot.global_position)
				if target() == spot.interactable:
					is_usable = true
					break
			if is_usable:
				break
		check(is_usable, "%s can be reached" % spot.name)
		if not is_usable:
			continue
		var before: int = list.get_done(spot.chore_id)
		Input.action_press(&"interact")
		await press_interact()
		check(await wait_until(func() -> bool: return not spot.is_needed, spot.seconds * spot.steps + 1.5), "%s gets done by holding the key" % spot.name)
		Input.action_release(&"interact")
		check(list.get_done(spot.chore_id) == before + spot.steps, "%s counts" % spot.name)
		check(not spot.interactable.can_interact and spot.collision_layer == 0, "%s is out of the way afterwards" % spot.name)
	for chore: ChoreData in list.chores:
		if chore.kind == ChoreData.Kind.SPOTS:
			check(list.get_needed(chore.id) > 0 and list.is_done(chore.id), "%s is ticked off" % chore.id)


func _floor(at: Vector3) -> float:
	var hit: Dictionary = player.get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(Vector3(at.x, 0.3, at.z), Vector3(at.x, -1.0, at.z), 1)
	)
	return (hit["position"] as Vector3).y + 0.03 if not hit.is_empty() else 0.05


func _can_stand(at: Vector3) -> bool:
	var shape: CapsuleShape3D = CapsuleShape3D.new()
	shape.radius = 0.3
	shape.height = 1.6
	var query: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
	query.shape = shape
	query.collision_mask = 1 | 8
	query.transform.origin = Vector3(at.x, _floor(at) + 0.95, at.z)
	return player.get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


## Restocking, spills and cartons are counted where they happen.
func _check_counted(list: ChoreList) -> void:
	await wait_physics(4)
	var spills: Array[Node] = get_tree().get_nodes_in_group(Spill.GROUP)
	check(spills.size() == list.get_needed(&"mopping"), "%d spills to mop up" % spills.size())
	for spill: Node in spills:
		(spill as Spill).clean(1.0)
	check(list.is_done(&"mopping"), "mopping is ticked off")
	EventBus.shelf_restocked.emit(5)
	check(list.get_done(&"restock") == 5 and not list.is_done(&"restock"), "restocking counts units")
	EventBus.shelf_restocked.emit(100)
	check(list.is_done(&"restock"), "restocking is ticked off")
	EventBus.chore_completed.emit(&"rubbish", 1)
	EventBus.chore_completed.emit(&"rubbish", 1)
	check(list.is_done(&"cartons") and list.count_left() == 0, "everything is ticked off")
	await wait_physics(2)


func _check_scenarios(list: ChoreList) -> void:
	var scenarios: ScenarioDirector = store.get_node("Chores/ScenarioDirector") as ScenarioDirector
	await stand(Vector3(-5.75, 0.05, -9.45), Vector3(-6.0, 1.4, 5.0))
	var pay: int = ShiftManager.paycheck
	check(scenarios.play(&"undone"), "something can come undone")
	check(list.count_left() == 1, "and is on the list again")
	check(scenarios.play(&"finished") and list.count_left() == 0 or list.count_left() == 1, "or do itself")
	check(ShiftManager.paycheck == pay, "without being paid twice")
	var phone: Phone = get_tree().get_first_node_in_group(Phone.GROUP) as Phone
	scenarios.play(&"phone")
	phone.interactable.interact(player)
	check(not phone.interactable.can_interact, "the phone can be answered, once")
	scenarios.play(&"extra_line")
	check(ScenarioDirector.LINES.any(func(line: String) -> bool: return (store.get_node("HUD/Root/Chores") as RichTextLabel).text.contains(line)), "the list has a line too many")
	await stand(Vector3(-22.0, -0.1, -24.0), Vector3(-30.0, 1.2, -30.0))
	check(scenarios.play(&"lantern_out"), "a lantern goes out")
	check(list.get_done(&"lanterns") == list.get_needed(&"lanterns") - 1, "and has to be lit again")


## Nothing finds a way in behind the counter, and nothing hits the clerk there.
func _check_counter() -> void:
	var grid: NavGrid = store.get_node("NavGrid") as NavGrid
	await stand(Vector3(-5.75, 0.05, -9.45), Vector3(-6.0, 1.4, 5.0))
	for behind: Vector3 in [player.global_position, Vector3(-8.7, 0.0, -9.6), Vector3(-4.6, 0.0, -10.6)]:
		var path: PackedVector3Array = grid.find_path(Vector3(0.5, 0.0, -3.35), behind)
		check(not path.is_empty() and path[-1].z > -8.9, "no way in to %s, only to %s" % [behind, path[-1] if not path.is_empty() else Vector3.INF])
	# The clerk does get in and out.
	await stand(Vector3(-8.78, 0.05, -10.2), Vector3(-8.78, 1.0, 0.0))
	Input.action_press(&"move_forward")
	await wait(1.6)
	Input.action_release(&"move_forward")
	check(player.global_position.z > -7.6, "the clerk can walk out, got to %s" % player.global_position)
	await stand(Vector3(-5.75, 0.05, -9.45), Vector3(-6.0, 1.4, 5.0))
	var hunter: Encounter = make_encounter(load("res://data/entities/long_arm.tres") as EntityData)
	hunter.is_noticed = true
	hunter._notice_age = hunter.get_data().danger_delay * 2.0
	hunter.entity.global_position = player.global_position + Vector3(0.0, 0.0, 0.6)
	hunter._update_danger()
	check(hunter.outcome == Encounter.Outcome.NONE, "the clerk is safe behind the counter")
	await stand(Vector3(-3.4, 0.05, -3.0), Vector3(0.0, 1.0, -3.0))
	hunter.entity.global_position = player.global_position + Vector3(0.0, 0.0, 0.6)
	hunter._update_danger()
	check(hunter.outcome == Encounter.Outcome.ATTACKED, "and nowhere else")
	ShiftManager.strikes = 0
	await wait(1.5)
	await stand(Vector3(-34.0, 0.0, -31.0), Vector3(-34.0, 1.0, -36.0))
	var ghost: EntityData = load("res://data/entities/window_woman.tres") as EntityData
	check(not director._can_start(PlannedEncounter.new(ghost, ghost.variants[0])), "nothing haunts the store while nobody is there")


func _check_pay(list: ChoreList) -> void:
	for spot: ChoreSpot in list.get_spots(&"lanterns"):
		if spot.is_needed:
			spot.finish_step()
	var pay: int = ShiftManager.paycheck
	var left: int = list.count_left()
	list._on_hour_changed(ShiftManager.shift.end_hour)
	check(ShiftManager.paycheck == pay + (ChoreList.ALL_DONE_BONUS if left == 0 else -left * ChoreList.UNDONE_COST), "the morning shift settles up, %d left" % left)
