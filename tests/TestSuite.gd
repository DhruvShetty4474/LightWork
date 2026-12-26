class_name TestSuite
extends Node
## Loads the real store and checks things in it. One suite per scene; see run.sh.

const STORE: PackedScene = preload("res://scenes/main/StoreMain.tscn")

var fails: int = 0
var checks: int = 0
var store: Node3D
var player: Player
var director: EncounterDirector
var stock: StoreStock
var checkout: Checkout
var human: EntityData = preload("res://data/human.tres")


func _ready() -> void:
	seed(5)
	# Not the player's own.
	Diary.load_from("user://test_diary.json")
	Diary.entries.clear()
	Settings.hourly_ghost = false
	store = STORE.instantiate() as Node3D
	# Whatever is dropped goes to the current scene, which has to be the store.
	get_tree().root.add_child.call_deferred(store)
	await store.ready
	get_tree().current_scene = store
	player = store.get_node("Player") as Player
	director = store.get_node("EncounterDirector") as EncounterDirector
	stock = StoreStock.find(get_tree())
	checkout = Checkout.find(get_tree())
	quiet()
	await wait_physics(12)
	# What the evening shift left on the floor would be counted as made by the test.
	for spill: Node in get_tree().get_nodes_in_group(Spill.GROUP):
		spill.queue_free()
	await run()
	print("%s  %d checks, %d failed" % [name, checks, fails])
	get_tree().quit(mini(fails, 1))


## Override with the checks.
func run() -> void:
	pass


func check(is_right: bool, what: String) -> void:
	checks += 1
	if not is_right:
		fails += 1
		print("FAIL  ", what)


## Nothing happens by itself: no arrivals, no weather events, no closing time.
func quiet() -> void:
	director._pending.clear()
	ShiftManager.plan.events.clear()
	(store.get_node("Atmosphere") as Node).set_process(false)
	ShiftManager.set_process(false)
	(store.get_node("Chores/ScenarioDirector") as Node).set_process(false)


func wait_physics(frames: int) -> void:
	for i: int in frames:
		await get_tree().physics_frame


## In game time, however fast the test runs.
func wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, false).timeout


func wait_until(condition: Callable, seconds: float) -> bool:
	var left: float = seconds
	while left > 0.0:
		if condition.call():
			return true
		await get_tree().process_frame
		left -= get_process_delta_time()
	return condition.call()


## Runs the game faster without making its steps any longer.
func speed_up(times: float) -> void:
	Engine.time_scale = times
	Engine.physics_ticks_per_second = int(60 * times)
	Engine.max_physics_steps_per_frame = 32


func stand(at: Vector3, look_at: Vector3) -> void:
	player.velocity = Vector3.ZERO
	player.global_position = at
	player._last_position = at
	player.rotation.y = atan2(at.x - look_at.x, at.z - look_at.z)
	await get_tree().process_frame
	await get_tree().process_frame
	var to: Vector3 = look_at - player.camera.global_position
	player.head.rotation.x = atan2(to.y, Vector2(to.x, to.z).length())
	await wait_physics(3)


func target() -> Interactable:
	return player._get_target()


func press_interact() -> void:
	player._try_interact()
	await wait_physics(2)


## Everything of one kind, wherever it is: shelves, boxes, hands and floor.
func count_units(product: ProductData) -> int:
	var total: int = 0
	for shelf: ProductShelf in stock.get_shelves():
		if shelf.product == product:
			total += shelf.stock
	for node: Node in get_tree().root.find_children("*", "RigidBody3D", true, false):
		if node.is_queued_for_deletion():
			continue
		if node is StockBox and (node as StockBox).product == product:
			total += (node as StockBox).quantity
		elif node is Product and (node as Product).data == product:
			total += 1
	return total


func load_folder(folder: String) -> Array[Resource]:
	var found: Array[Resource] = []
	for file: String in ResourceLoader.list_directory(folder):
		if file.ends_with(".tres"):
			found.append(load(folder.path_join(file)) as Resource)
	return found


func make_encounter(data: EntityData, profile_id: String = "") -> Encounter:
	var planned: PlannedEncounter = PlannedEncounter.new(data, data.variants[0])
	if data.is_customer():
		var profiles: Array[CustomerProfile] = CustomerProfile.load_all()
		planned.profile = profiles.pick_random() as CustomerProfile
		if not profile_id.is_empty():
			planned.profile = load("res://data/customers/%s.tres" % profile_id) as CustomerProfile
	return director.start_encounter(planned)


func _tidy_up() -> void:
	for node: Node in get_tree().get_nodes_in_group(Carryable.GROUP):
		if node is Product:
			node.queue_free()
