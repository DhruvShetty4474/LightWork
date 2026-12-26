extends TestSuite
## What is only heard, and the one thing that comes for the clerk.

var _caught: int = 0
var scenarios: ScenarioDirector


func run() -> void:
	speed_up(5.0)
	scenarios = store.get_node("Chores/ScenarioDirector") as ScenarioDirector
	EventBus.caught.connect(func(_seconds: float) -> void: _caught += 1)
	_check_nobody_shows()
	await _check_everything_happens()
	await _check_it_stops_when_looked_for()
	await _check_hunt_at_the_counter()
	await _check_light()
	await _check_glimpse()
	await _check_caught(Vector3(4.55, 0.05, -5.3), "in the shop")
	await _check_caught(Vector3(5.6, 0.05, -10.6), "in the staff room")
	await _check_caught(Vector3(-22.0, -0.1, -24.0), "on the trail")


func _check_nobody_shows() -> void:
	for level: String in ["easy", "normal", "hard"]:
		var shift: ShiftData = load("res://data/shifts/%s.tres" % level) as ShiftData
		for i: int in 20:
			var plan: SessionPlan = SessionGenerator.generate(shift, i)
			check(plan.encounters.all(func(visit: PlannedEncounter) -> bool: return visit.entity.is_human()), "%s night %d has no monsters walking about" % [level, i])
			check(plan.notes.size() == 2 and plan.rules.any(func(rule: RuleData) -> bool: return rule.id == &"crickets"), "%s night %d has its notes and says what to do" % [level, i])


## Everything has something to work with, and none of it puts a figure in the world.
func _check_everything_happens() -> void:
	for place: Array in [[ScenarioDirector.INSIDE, Vector3(-5.75, 0.05, -9.45), Vector3(-6.0, 1.4, 5.0)], [ScenarioDirector.WOODS, Vector3(-22.0, -0.1, -24.0), Vector3(-30.0, 1.2, -30.0)]]:
		await stand(place[1] as Vector3, place[2] as Vector3)
		var list: ChoreList = ChoreList.find(get_tree())
		for kind: StringName in place[0]:
			if kind in [&"undone", &"lantern_out", &"finished"]:
				continue
			var happened: bool = false
			for i: int in 12:
				happened = happened or scenarios.play(kind)
			check(happened, "%s happens" % kind)
			for i: int in 60:
				await get_tree().process_frame
				scenarios._play_score(0.2)
			check(scenarios._score.is_empty(), "%s ends" % kind)
		check(list != null and get_tree().get_nodes_in_group(&"entities").is_empty(), "nobody is there")
	await wait(8.0)
	check(not ShiftManager.is_disturbed(&"blackout"), "the lights are back on")
	_tidy_up()


## Somebody is talking in the staff room, until the door is reached.
func _check_it_stops_when_looked_for() -> void:
	await stand(Vector3(-5.75, 0.05, -9.45), Vector3(-6.0, 1.4, 5.0))
	scenarios._work_in(&"Staff")
	scenarios._play_score(0.1)
	check(not scenarios._score.is_empty(), "somebody is at work in the staff room")
	await stand(Vector3(4.9, 0.05, -10.6), Vector3(6.6, 1.0, -10.7))
	scenarios._play_score(0.1)
	check(scenarios._score.is_empty(), "until the clerk goes to look")
	for i: int in 40:
		var room: StringName = scenarios._pick_room()
		check(room != &"Staff", "nothing is heard in the room the clerk is in")


func _check_hunt_at_the_counter() -> void:
	await stand(Vector3(-5.75, 0.05, -9.45), Vector3(-6.0, 1.4, 5.0))
	var it: Pursuer = scenarios.start_hunt()
	check(not it._body.visible_to_eye and it.global_position.distance_to(player.global_position) > 15.0, "it starts far off and unseen")
	check(await wait_until(func() -> bool: return AudioManager.hush > 0.8, 7.0), "the crickets stop")
	check(it.step == Pursuer.Step.CIRCLE, "and there is time to get to the counter")
	check(await wait_until(func() -> bool: return not is_instance_valid(it) or it.step == Pursuer.Step.WAIT, 90.0), "it comes in as far as the counter")
	check(is_instance_valid(it) and it.global_position.z > -8.3 and Pursuer._flat(it.global_position).distance_to(Vector2(-5.75, -9.45)) < 4.5, "and stays on the other side, at %s" % (it.global_position if is_instance_valid(it) else Vector3.INF))
	check(await wait_until(func() -> bool: return not is_instance_valid(it), 40.0), "then it goes")
	check(_caught == 0 and ShiftManager.strikes == 0, "nothing happened to the clerk")
	check(AudioManager.hush < 0.1 and not ShiftManager.is_disturbed(&"lights"), "and the crickets are back")


func _check_light() -> void:
	await stand(Vector3(-24.0, -0.1, -25.4), Vector3(-30.0, 1.2, -30.0))
	var it: Pursuer = scenarios.start_hunt()
	it.step = Pursuer.Step.HUNT
	it.global_position = Vector3(-28.8, -0.14, -29.0)
	if not player.flashlight.visible:
		player.flashlight.toggle()
	await stand(Vector3(-24.0, -0.1, -25.4), it.global_position + Vector3.UP * 1.3)
	var at: Vector3 = it.global_position
	await wait(1.5)
	check(it.global_position.distance_to(at) < 0.4, "light holds it where it is")
	player.flashlight.toggle()
	await wait(1.0)
	check(is_instance_valid(it) and it.global_position.distance_to(at) > 1.0, "and it comes on in the dark")
	it.queue_free()
	await wait_physics(3)


func _check_glimpse() -> void:
	await stand(Vector3(-22.0, -0.1, -24.0), Vector3(-30.0, 1.2, -30.0))
	var it: Pursuer = scenarios.start_hunt()
	it.set_physics_process(false)
	it.global_position = Vector3(-30.0, -0.14, -30.0) + Vector3(-1.6, 0.0, -1.2)
	it._hidden = 0.0
	it._update_glimpse(12.0, 0.1)
	check(it._body.visible_to_eye and it._body.visual.visible, "there may be a shape among the trees")
	for i: int in 8:
		it._update_glimpse(12.0, 0.1)
	check(not it._body.visible_to_eye and not it._body.visual.visible, "gone at the second look")
	it._hidden = 0.0
	it._update_glimpse(6.0, 0.1)
	check(not it._body.visible_to_eye, "and never close by")
	it.queue_free()
	await wait_physics(3)


func _check_caught(at: Vector3, where: String) -> void:
	_caught = 0
	ShiftManager.strikes = 0
	await stand(at, at + Vector3(0.0, 1.0, 3.0))
	var it: Pursuer = scenarios.start_hunt()
	check(await wait_until(func() -> bool: return _caught > 0, 95.0), "it gets a clerk who stays put %s, got to %s" % [where, it.global_position if is_instance_valid(it) else Vector3.INF])
	check(await wait_until(func() -> bool: return not is_instance_valid(it), 5.0), "and is gone")
	await wait(0.3)
	check(ShiftManager.strikes == 1, "that is one strike, not %d" % ShiftManager.strikes)
	check(Responses.is_held(Responses.AT_COUNTER, player, null), "the clerk comes to behind the counter")
	check(not ShiftManager.is_disturbed(&"blackout") and not ShiftManager.is_disturbed(&"lights"), "with the lights on")
	ShiftManager.strikes = 0
