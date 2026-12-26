extends TestSuite
## Whole visits: shopping from real shelves, queueing, giving up, and leaving without getting stuck.

const STUCK_SECONDS: float = 20.0


func run() -> void:
	speed_up(10.0)
	for profile: CustomerProfile in CustomerProfile.load_all():
		await _visit(profile)
	await _nothing_to_buy()
	await _fumble()


func _count_all() -> int:
	var total: int = 0
	for product: ProductData in ProductData.load_all():
		total += count_units(product)
	return total


func _visit(profile: CustomerProfile) -> void:
	var before: int = _count_all()
	var encounter: Encounter = make_encounter(human, String(profile.id))
	var entity: Entity = encounter.entity
	var last: Vector3 = entity.global_position
	var still: float = 0.0
	var worst_still: float = 0.0
	var fastest: float = 0.0
	var window: float = 0.0
	var window_start: Vector3 = last
	var left: float = 240.0
	# Nodes move after this signal, so what has moved by now moved in the frame before.
	var frame: float = 0.0
	var errand: Array = []
	while is_instance_valid(entity) and not entity.is_waiting and encounter.outcome == Encounter.Outcome.NONE and left > 0.0:
		await get_tree().process_frame
		var delta: float = get_process_delta_time()
		left -= delta
		if not is_instance_valid(entity):
			break
		var moved: float = entity.global_position.distance_to(last)
		# Two things from shelves above each other take a while. Stuck is when nothing at all happens.
		var behaviour: CustomerBehaviour = entity.behaviour as CustomerBehaviour
		var now: Array = [behaviour._step, behaviour._visited.size()]
		still = still + delta if moved < 0.001 and now == errand else 0.0
		errand = now
		worst_still = maxf(worst_still, still)
		last = entity.global_position
		window += frame
		frame = delta
		if window > 0.3:
			fastest = maxf(fastest, last.distance_to(window_start) / window)
			window = 0.0
			window_start = last
	check(is_instance_valid(entity) and entity.is_waiting, "%s gets to the till (%s, %.0f s left)" % [profile.id, "gone" if not is_instance_valid(entity) else "gave up: %s, step %d, %d visited" % [entity.gave_up_because, (entity.behaviour as CustomerBehaviour)._step, (entity.behaviour as CustomerBehaviour)._visited.size()], left])
	check(worst_still < STUCK_SECONDS, "%s never stands still too long (%.0f s)" % [profile.id, worst_still])
	check(fastest < profile.walk_speed * 2.5, "%s doesn't skip or teleport (%.1f m/s)" % [profile.id, fastest])
	if not is_instance_valid(entity) or not entity.is_waiting:
		director.active.clear()
		return
	await wait(3.0)
	for item: Product in checkout._waiting:
		check(item.is_inside_tree() and item.visible, "%s's %s is really there" % [profile.id, item.data.id])
	check(_count_all() == before, "%s's shopping came off the shelves: %d, %d" % [profile.id, _count_all(), before])
	encounter.last_action = Responses.REFUSE
	encounter._finish(Encounter.Outcome.LEFT)
	check(await wait_until(func() -> bool: return get_tree().get_nodes_in_group(&"entities").is_empty(), 40.0), "%s leaves" % profile.id)
	check(_count_all() == before, "%s takes nothing unpaid: %d, %d" % [profile.id, _count_all(), before])
	_tidy_up()
	await wait_physics(3)


func _nothing_to_buy() -> void:
	var kept: Dictionary[ProductShelf, int] = {}
	for shelf: ProductShelf in stock.get_shelves():
		kept[shelf] = shelf.stock
		shelf.assign(shelf.product, 0)
	var encounter: Encounter = make_encounter(human)
	while (encounter.entity.behaviour as CustomerBehaviour)._fuel > 0:
		director.active.clear()
		checkout._queue.clear()
		encounter.entity.free()
		encounter = make_encounter(human)
	check(await wait_until(func() -> bool: return encounter.outcome == Encounter.Outcome.LEFT, 10.0), "with empty shelves they walk out")
	for shelf: ProductShelf in kept:
		shelf.assign(shelf.product, kept[shelf])
	await wait_until(func() -> bool: return get_tree().get_nodes_in_group(&"entities").is_empty(), 40.0)


func _fumble() -> void:
	var encounter: Encounter = make_encounter(human)
	var entity: Entity = encounter.entity
	var shopper: CustomerBehaviour = entity.behaviour as CustomerBehaviour
	entity.hands.hold(Product.create(load("res://data/products/water.tres") as ProductData))
	shopper._fumble(entity)
	await wait(1.4)
	var dropped: Array[Node] = get_tree().get_nodes_in_group(Carryable.GROUP).filter(func(node: Node) -> bool: return node is Product)
	check(dropped.size() >= 1 and (dropped[0] as Product).global_position.y < 0.3, "what they drop lands on the floor")
	encounter._finish(Encounter.Outcome.LEFT)
	await wait_until(func() -> bool: return get_tree().get_nodes_in_group(&"entities").is_empty(), 60.0)
	_tidy_up()
