extends TestSuite
## The till, in every way a sale can go.


func run() -> void:
	speed_up(3.0)
	seed(8)
	await _sell(false)
	await _sell(true)
	await _wrong_change()
	await _refuse()
	await _fuel_only()
	await _queue()


func _customer(count: int) -> Entity:
	var encounter: Encounter = make_encounter(human)
	var entity: Entity = encounter.entity
	entity.behaviour.leave(entity)
	entity.stop()
	for connection: Dictionary in entity.arrived.get_connections():
		entity.arrived.disconnect(connection["callable"] as Callable)
	entity.behaviour = EntityBehaviour.new()
	entity.global_position = checkout.get_spot(0)
	for i: int in count:
		entity.hands.hold(Product.create(ProductData.load_all().pick_random() as ProductData))
		entity.hands.put_in_basket()
	checkout.join(entity)
	return entity


func _price(goods: Array[Product]) -> int:
	return goods.reduce(func(sum: int, item: Product) -> int: return sum + item.data.price, 0) as int


func _ring_up(entity: Entity, count: int, pays_cash: bool) -> int:
	var goods: Array[Product] = entity.hands.take_goods()
	var price: int = _price(goods)
	checkout.receive(entity, goods, 0, pays_cash)
	entity.set_waiting(true)
	check(checkout.state == Checkout.State.AWAITING_GOODS, "goods go on the counter")
	await wait(0.4 * count + 1.0)
	for item: Product in goods:
		check(item.global_position.y > 0.85 and item.global_position.y < 1.2, "%s stands on the counter (%.2f)" % [item.data.id, item.global_position.y])
		var eye: Vector3 = Vector3(clampf(item.global_position.x, -6.45, -4.45), 0.05, -7.45)
		await stand(eye, item.global_position + Vector3.UP * item.data.size.y * 0.5)
		var seen: String = "nothing" if target() == null else "%s: %s" % [target().get_parent().name, target().get_prompt()]
		check(seen.contains("Scan"), "%s can be scanned from behind the counter, saw %s" % [item.data.id, seen])
		item._on_interacted(player)
	await wait_until(func() -> bool: return checkout.state == Checkout.State.PAYMENT_PENDING, 6.0)
	check(checkout.total == price, "the total is the sum of the prices: %d, %d" % [checkout.total, price])
	return price


func _sell(pays_cash: bool) -> void:
	var entity: Entity = _customer(3)
	var encounter: Encounter = director.active[-1]
	checkout.card_decline_chance = 0.0
	var pay: int = ShiftManager.paycheck
	await _ring_up(entity, 3, pays_cash)
	if pays_cash:
		check(checkout.cash.visible and not checkout.terminal.can_interact, "cash is on the counter")
		checkout._take_cash()
		var due: int = checkout.tendered - checkout.total
		for note: int in Checkout.NOTES:
			while due >= note:
				checkout._count_change(note)
				due -= note
		if checkout.tendered > checkout.total:
			checkout.serve(entity)
	else:
		check(checkout.terminal.can_interact, "the card terminal is ready")
		checkout._charge_card()
		await wait(checkout.card_seconds + 0.2)
	check(checkout.state == Checkout.State.COMPLETED, "paid by %s" % ("cash" if pays_cash else "card"))
	await wait_physics(2)
	encounter.is_noticed = true
	checkout.serve(entity)
	check(encounter.outcome == Encounter.Outcome.HANDLED, "handing over the bag serves the customer")
	check(ShiftManager.paycheck > pay, "and pays")
	check(checkout.customer == null and checkout.state == Checkout.State.IDLE, "the till is ready for the next one")
	entity.queue_free()
	await wait_physics(3)


func _wrong_change() -> void:
	for extra: int in [-1, 5]:
		var entity: Entity = _customer(1)
		var encounter: Encounter = director.active[-1]
		await _ring_up(entity, 1, true)
		checkout.tendered = checkout.total + 4
		checkout._take_cash()
		checkout._count_change(1)
		checkout._count_change(1)
		checkout._count_change(1)
		var pay: int = ShiftManager.paycheck
		if extra > 0:
			checkout._count_change(5)
		checkout.serve(entity)
		if extra < 0:
			check(checkout.state == Checkout.State.ERROR, "short change is refused")
			checkout._count_change(1)
			checkout.serve(entity)
			check(checkout.state == Checkout.State.COMPLETED and ShiftManager.paycheck == pay, "and can be put right")
		else:
			check(checkout.state == Checkout.State.COMPLETED and ShiftManager.paycheck == pay - 4, "too much change comes out of the pay")
		encounter.is_noticed = true
		checkout.serve(entity)
		entity.queue_free()
		await wait_physics(3)


func _refuse() -> void:
	var entity: Entity = _customer(4)
	var encounter: Encounter = director.active[-1]
	var goods: Array[Product] = entity.hands.goods.duplicate()
	checkout.receive(entity, entity.hands.take_goods(), 0, false)
	entity.set_waiting(true)
	await wait(2.6)
	goods[0]._on_interacted(player)
	await wait(1.5)
	encounter.is_noticed = true
	encounter.last_action = Responses.REFUSE
	encounter._finish(Encounter.Outcome.LEFT)
	await wait(1.0)
	check(checkout.state == Checkout.State.IDLE, "a refusal clears the till")
	for item: Product in goods:
		check(is_instance_valid(item) and item.visible and not item.takeover.is_valid(), "refused goods stay behind")
		check(item.global_position.y > 0.8 and item.global_basis.y.y > 0.9, "%s stands on the counter still (%.2f)" % [item.data.id, item.global_position.y])
		check(player.hands.take(item), "and can be put away")
		player.hands.discard()
		await wait_physics(1)
	if is_instance_valid(entity):
		entity.queue_free()
	await wait_physics(3)


func _fuel_only() -> void:
	var entity: Entity = _customer(0)
	var encounter: Encounter = director.active[-1]
	checkout.receive(entity, [] as Array[Product], 30, false)
	entity.set_waiting(true)
	check(checkout.state == Checkout.State.PAYMENT_PENDING and checkout.total == 30, "fuel is paid for without goods")
	checkout._charge_card()
	await wait(checkout.card_seconds + 0.2)
	encounter.is_noticed = true
	checkout.serve(entity)
	check(encounter.outcome == Encounter.Outcome.HANDLED, "and served")
	entity.queue_free()
	await wait_physics(3)


func _queue() -> void:
	var people: Array[Entity] = []
	for i: int in 3:
		people.append(_customer(0))
	for i: int in 3:
		people[i].global_position = checkout.get_spot(checkout.get_place(people[i]))
	check(people[0].global_position.distance_to(people[1].global_position) > 0.6, "people in line don't overlap")
	check(people[1].global_position.distance_to(people[2].global_position) > 0.6, "nor further back")
	checkout.receive(people[0], [] as Array[Product], 20, false)
	checkout.finish(people[0], false)
	check(checkout.get_place(people[1]) == 0 and checkout.state == Checkout.State.APPROACHING, "the next one moves up")
	for entity: Entity in people:
		checkout.finish(entity, false)
		entity.queue_free()
	director.active.clear()
	await wait_physics(3)
