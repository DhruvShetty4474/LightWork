extends TestSuite
## The building: every spot reachable and on camera, doors, lights, storage, files and settings.


func run() -> void:
	_check_files("res://")
	_check_places()
	await _check_doors()
	await _check_power()
	await _check_storage()
	await _check_house_rules()
	await _check_consecutive_sessions()


## Everything the project mentions exists and loads.
func _check_files(folder: String) -> void:
	for sub: String in DirAccess.get_directories_at(folder):
		if not sub.begins_with(".") and not sub in ["zz", "tools"]:
			_check_files(folder.path_join(sub))
	for file: String in DirAccess.get_files_at(folder):
		if not file.get_extension() in ["tscn", "tres"]:
			continue
		var path: String = folder.path_join(file)
		check(load(path) != null, "%s loads" % path)
		for dependency: String in ResourceLoader.get_dependencies(path):
			var target_path: String = dependency.get_slice("::", 2) if dependency.contains("::") else dependency
			if target_path.begins_with("res://"):
				check(ResourceLoader.exists(target_path), "%s needs %s" % [path, target_path])


func _check_places() -> void:
	var grid: NavGrid = store.get_node("NavGrid") as NavGrid
	for group: StringName in [&"spawn_aisle", &"spawn_haunt", &"spawn_storage", &"spawn_window", &"haunt_route", &"browse_spot", &"customer_spot", &"spawn_tenant"]:
		var places: Array[Node] = get_tree().get_nodes_in_group(group)
		check(not places.is_empty(), "%s has places" % group)
		for place: Node in places:
			var at: Vector3 = (place as Node3D).global_position
			check(
				get_tree().get_nodes_in_group(&"cctv_cameras").any(func(camera: Node) -> bool: return (camera as CCTVCamera).covers(at + Vector3.UP * 1.2)),
				"%s is on some camera" % place.name
			)
			if group == &"spawn_window":
				continue
			_check_path(grid, at, String(place.name))
	for shelf: ProductShelf in stock.get_shelves():
		if shelf.position.y < 0.8:
			_check_path(grid, shelf.get_stand_point(), String(shelf.shelf_id))


func _check_path(grid: NavGrid, at: Vector3, label: String) -> void:
	var path: PackedVector3Array = grid.find_path(Vector3(-4.0, -0.12, 10.5), at)
	check(path.size() > 0 and path[-1].distance_to(at) < 0.75, "%s can be walked to (%s ends at %s)" % [label, at, "nowhere" if path.is_empty() else str(path[-1])])


func _check_doors() -> void:
	for node: Node in get_tree().get_nodes_in_group(Door.GROUP) + get_tree().get_nodes_in_group(Door.CASE_GROUP):
		var door: Door = node as Door
		for i: int in 3:
			door.open()
			check(door.is_open, "%s opens, time %d" % [door.get_path(), i])
			await wait(0.02)
			door.close()
			check(not door.is_open, "%s closes, time %d" % [door.get_path(), i])


func _check_power() -> void:
	var lights: StoreLights = store.get_node("Lights") as StoreLights
	ShiftManager.set_disturbance(&"blackout", true)
	await wait_physics(3)
	check(lights._level == 0.0 and lights.lit_materials[0].emission_energy_multiplier == 0.0, "a blackout puts out lamps and tubes")
	ShiftManager.set_disturbance(&"blackout", false)
	await wait_physics(3)
	check(lights._level == 1.0 and lights.lit_materials[0].emission_energy_multiplier > 0.5, "and they come back")
	var atmosphere: Atmosphere = store.get_node("Atmosphere") as Atmosphere
	for kind: StringName in Atmosphere.EVENTS:
		atmosphere.play_event(kind)
		await wait(0.1)
	# Including the one that cuts the power.
	check(await wait_until(func() -> bool: return not ShiftManager.is_disturbed(&"blackout"), 30.0), "a power cut ends by itself")


func _check_storage() -> void:
	var rule: ForbiddenZoneRule = (load("res://data/house_rules/backroom_hours.tres") as ForbiddenZoneRule).duplicate() as ForbiddenZoneRule
	rule._hour = 1
	var zone: OccupiedZone = store.get_node("Zones/StorageZone") as OccupiedZone
	await stand(Vector3(-5.75, 0.05, -7.45), Vector3(0.0, 1.0, -3.0))
	rule.check(59)
	check(zone._occupant == null, "the storage room is empty before its hour")
	rule.check(60)
	await wait_physics(2)
	check(zone._occupant != null, "and occupied from then on")
	var strikes: int = ShiftManager.strikes
	await stand(Vector3(1.9, 0.05, -10.4), Vector3(4.0, 1.0, -10.4))
	check(await wait_until(func() -> bool: return ShiftManager.strikes == strikes + 1, 6.0), "walking in is a strike")
	await wait(2.5)
	check(zone._occupant == null and not ShiftManager.is_disturbed(&"blackout"), "then it is gone and the lights are back")
	ShiftManager.strikes = 0
	await stand(Vector3(-5.75, 0.05, -7.45), Vector3(0.0, 1.0, -3.0))


func _check_house_rules() -> void:
	for resource: Resource in load_folder("res://data/house_rules"):
		var rule: HouseRule = resource.duplicate() as HouseRule
		rule.prepare(RandomNumberGenerator.new())
		check(not rule.get_text().is_empty(), "%s has a text" % rule.id)
		var pay: int = ShiftManager.paycheck
		var strikes: int = ShiftManager.strikes
		rule.break_rule()
		check(ShiftManager.paycheck < pay or ShiftManager.strikes > strikes, "breaking %s costs something" % rule.id)
		await wait_physics(2)
	ShiftManager.strikes = 0


## Three nights in a row in the same game, the way a restart does it.
func _check_consecutive_sessions() -> void:
	var nodes: Array[int] = []
	for i: int in 3:
		store.queue_free()
		await wait_physics(3)
		store = STORE.instantiate() as Node3D
		get_tree().root.add_child(store)
		get_tree().current_scene = store
		await wait_physics(10)
		nodes.append(int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)))
		check(ShiftManager.is_running and ShiftManager.strikes == 0, "night %d starts fresh" % (i + 1))
		check(StoreStock.find(get_tree()).get_boxes().size() >= 24, "night %d has its cartons" % (i + 1))
	check(absi(nodes[2] - nodes[1]) < 400, "nothing piles up between nights: %s nodes" % [nodes])
	check(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT) < 5, "no forgotten nodes: %d" % Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
