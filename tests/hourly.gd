extends TestSuite
## The "Ghost every hour" switch.


func run() -> void:
	await _night(true)
	await _night(false)
	await _busy()
	_menu()


func _start() -> void:
	director.active.clear()
	for entity: Node in get_tree().get_nodes_in_group(&"entities"):
		entity.queue_free()
	var shift: ShiftData = load("res://data/shifts/normal.tres") as ShiftData
	ShiftManager.start_shift(shift, SessionGenerator.generate(shift, 4, null, true))
	ShiftManager.set_process(false)


func _ghosts() -> Array[Encounter]:
	return director.active.filter(func(encounter: Encounter) -> bool: return encounter.get_data().category == EntityData.Category.GHOST)


func _send_off() -> void:
	for encounter: Encounter in director.active.duplicate():
		director.active.erase(encounter)
		encounter.entity.queue_free()


func _night(is_on: bool) -> void:
	Settings.hourly_ghost = is_on
	_start()
	var came: Array[int] = []
	while ShiftManager.is_running:
		ShiftManager.advance_clock(ShiftManager.shift.seconds_per_hour / 60.0 + 0.0001)
		if not _ghosts().is_empty():
			came.append(ShiftManager.hour * 60 + ShiftManager.minute)
		_send_off()
	await wait_physics(2)
	if is_on:
		var on_the_hour: Array[int] = [60, 120, 180, 240, 300]
		check(came == on_the_hour, "switched on, it comes on the hour and at no other time: %s" % [came])
	else:
		check(came.any(func(minute: int) -> bool: return minute % 60 != 0), "switched off, it keeps its own times: %s" % [came])


## Something else is haunting the shop as the clock strikes.
func _busy() -> void:
	Settings.hourly_ghost = true
	_start()
	director._pending.clear()
	ShiftManager.advance_clock(ShiftManager.shift.seconds_per_hour + 0.01)
	check(_ghosts().size() == 1, "one at one o'clock")
	ShiftManager.advance_clock(ShiftManager.shift.seconds_per_hour * 2.0)
	check(_ghosts().size() == 1 and director._pending.size() == 1, "never two at once, and they don't pile up")
	_send_off()
	ShiftManager.advance_clock(ShiftManager.shift.seconds_per_hour / 30.0)
	check(_ghosts().size() == 1 and director._pending.is_empty(), "the late one comes when the first has gone")
	_send_off()
	Settings.hourly_ghost = false
	await wait_physics(2)


func _menu() -> void:
	var menu: PauseMenu = store.find_children("*", "PauseMenu", true, false)[0] as PauseMenu
	var children: Array[Node] = menu.game_rows.get_children()
	for i: int in children.size() - 1:
		if children[i] is Label and (children[i] as Label).text == "Ghost every hour":
			(children[i + 1] as CheckButton).button_pressed = true
			check(Settings.hourly_ghost, "the switch in the menu works")
			Settings.hourly_ghost = false
			return
	check(false, "the menu has the switch")
