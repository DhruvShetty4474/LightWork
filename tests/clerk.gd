extends TestSuite
## The clerk: how they walk, grab, carry a basket, and what they see of themselves.

const OPEN_FLOOR: Vector3 = Vector3(-3.9, 0.05, -1.9)


func run() -> void:
	await _hold_to_take()
	await _customer_hands()
	await _climb_kerb()
	await _stop_and_turn()
	await _push()
	await _basket()
	_pack_everything()
	await _own_hands()


## Nobody lets go of a key within one frame.
func _hold_to_take() -> void:
	var shelf: ProductShelf = null
	for candidate: ProductShelf in stock.get_shelves():
		if candidate.door == null and candidate.shelf_type == &"dry" and candidate.position.y > 0.6 and candidate.stock > 2:
			shelf = candidate
			break
	var before: int = shelf.stock
	var front: Vector3 = shelf.get_front().origin
	await stand(shelf.get_stand_point() + Vector3.UP * 0.02, front + Vector3.UP * 0.05)
	Input.action_press("interact")
	await press_interact()
	var lost: int = 0
	for i: int in 60:
		await get_tree().physics_frame
		lost += 1 if player.hands.held == null else 0
	Input.action_release("interact")
	check(lost == 0 and shelf.stock == before - 1, "holding the key keeps hold of the product (empty-handed %d of 60 frames)" % lost)
	player.hands.discard()
	await wait_physics(2)


## Goods and baskets hang from the hand, in front of the elbow rather than behind it.
func _customer_hands() -> void:
	var encounter: Encounter = make_encounter(human)
	var entity: Entity = encounter.entity
	entity.hands.hold(Product.create(load("res://data/products/water.tres") as ProductData))
	await wait(0.5)
	var skeleton: Skeleton3D = entity.visual._skeleton
	var elbow: Vector3 = skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("ForeR")).origin
	var palm: Vector3 = entity.hands._palm(entity.hands._right, 1.0)
	check(palm.y < elbow.y - 0.15, "a customer's palm is below the elbow (%s)" % entity.to_local(palm).snappedf(0.01))
	check(entity.to_local(palm).z < entity.to_local(elbow).z + 0.12, "and not behind their back (%.2f)" % entity.to_local(palm).z)
	encounter._finish(Encounter.Outcome.LEFT)
	entity.queue_free()
	director.active.clear()
	await wait_physics(3)


## The shop floor is a kerb above the forecourt.
func _climb_kerb() -> void:
	(store.get_node("Doors/FrontDoors") as Node3D).process_mode = Node.PROCESS_MODE_INHERIT
	await stand(Vector3(-6.0, -0.1, 1.6), Vector3(-6.0, 1.5, -3.0))
	Input.action_press("move_forward")
	await wait(2.2)
	Input.action_release("move_forward")
	check(player.global_position.y > -0.03 and player.global_position.z < -0.6, "walks up the kerb into the shop (%s)" % player.global_position)
	await wait(0.4)


func _stop_and_turn() -> void:
	await stand(OPEN_FLOOR, OPEN_FLOOR + Vector3(0.0, 1.5, -3.0))
	Input.action_press("move_forward")
	await wait(0.35)
	check(absf(player.velocity.length() - player.speed) < 0.1, "walking pace within a third of a second (%.2f)" % player.velocity.length())
	Input.action_release("move_forward")
	var from: Vector3 = player.global_position
	await wait(0.4)
	check(player.global_position.distance_to(from) < 0.3, "stops where it should, not after a slide (%.2f m)" % player.global_position.distance_to(from))
	var steps: float = player._steps
	await wait(0.3)
	check(is_equal_approx(steps, player._steps), "no steps while standing")


func _push() -> void:
	await stand(OPEN_FLOOR, OPEN_FLOOR + Vector3(0.0, 1.5, -3.0))
	var item: Product = Product.create(load("res://data/products/cola.tres") as ProductData)
	item.release(store, Transform3D(Basis.IDENTITY, OPEN_FLOOR + Vector3(0.0, 0.0, -0.8)))
	await wait(0.4)
	var from: Vector3 = item.global_position
	Input.action_press("move_forward")
	await wait(0.5)
	Input.action_release("move_forward")
	check(item.global_position.distance_to(from) > 0.15, "things underfoot are kicked aside (%.2f m)" % item.global_position.distance_to(from))
	await wait(1.5)
	check(item.global_position.y > -0.05 and item.global_position.y < 0.3, "and stay on the floor (%.2f)" % item.global_position.y)
	item.queue_free()
	await wait_physics(2)


func _basket() -> void:
	var hands: Hands = player.hands
	var pile: BasketStack = store.get_node("Storage/BasketStack") as BasketStack
	var baskets: int = pile.count
	await stand(pile.global_position + Vector3(0.0, 0.04, -1.1), pile.global_position + Vector3.UP * 0.3)
	check(target() == pile.interactable, "the pile of baskets can be aimed at")
	await press_interact()
	check(hands.basket != null and hands.held == null and pile.count == baskets - 1, "a basket goes in the left hand")
	var cola: ProductData = load("res://data/products/cola.tres") as ProductData
	var shelf: ProductShelf = null
	for candidate: ProductShelf in stock.get_shelves():
		if candidate.door == null and candidate.shelf_type == &"dry" and candidate.position.y > 0.6 and candidate.stock > 3:
			shelf = candidate
			break
	var product: ProductData = shelf.product
	var total: int = count_units(product)
	var before: int = shelf.stock
	for i: int in 2:
		var front: Vector3 = shelf.get_front().origin
		await stand(shelf.get_stand_point() + Vector3.UP * 0.02, front + Vector3.UP * 0.05)
		await press_interact()
		await wait(0.4)
	check(hands.basket.get_count() == 2 and hands.held == null and shelf.stock == before - 2, "products go from the shelf into the basket: %d" % hands.basket.get_count())
	hands.swap_with_basket()
	check(hands.held is Product and hands.basket.get_count() == 1, "one key takes the last one out")
	var front: Vector3 = shelf.get_front().origin
	await stand(shelf.get_stand_point() + Vector3.UP * 0.02, front + Vector3.UP * 0.05)
	await press_interact()
	check(hands.held == null and shelf.stock == before - 1, "and it goes back on the shelf")
	check(count_units(product) == total, "nothing lost or invented: %d, %d" % [count_units(product), total])
	var carton: StockBox = StockBox.create(cola, 4)
	carton.release(store, Transform3D(Basis.IDENTITY, OPEN_FLOOR + Vector3(1.0, 0.0, 0.0)))
	check(not hands.take(carton) and hands.basket != null, "a carton needs both hands")
	await stand(OPEN_FLOOR, OPEN_FLOOR + Vector3(0.0, 0.0, -1.1))
	var basket: ShoppingBasket = hands.basket
	player._try_alt_interact()
	await wait(0.6)
	check(hands.basket == null and not basket.is_held and basket.global_basis.y.y > 0.97 and basket.global_position.y < 0.1, "it is put down standing (%s)" % basket.global_position)
	check(basket.get_count() == 1 and basket.peek().is_held and absf(basket.peek().position.y) < 0.2, "with everything still in it")
	hands.take(Product.create(cola))
	await stand(OPEN_FLOOR, basket.global_position + Vector3.UP * 0.1)
	check(target() == basket.interactable, "it can be aimed at on the floor")
	await press_interact()
	check(hands.held == null and basket.get_count() == 2, "and filled there")
	await press_interact()
	check(hands.basket == basket, "and picked up again")
	while basket.get_count() > 0:
		hands.take_from(basket)
		hands.discard()
	await stand(pile.global_position + Vector3(0.0, 0.04, -1.1), pile.global_position + Vector3.UP * 0.3)
	await press_interact()
	check(hands.basket == null and pile.count == baskets, "an empty one goes back on the pile")
	carton.queue_free()
	await wait_physics(2)


## Nothing in a basket sticks through anything else, or out of the sides.
func _pack_everything() -> void:
	var taken: Array[AABB] = []
	var too_big: int = 0
	for product: ProductData in ProductData.load_all():
		if ShoppingBasket.pack(product.size, [] as Array[AABB]).is_empty():
			too_big += 1
		var spot: Array = ShoppingBasket.pack(product.size, taken)
		if spot.is_empty():
			continue
		var box: AABB = spot[1] as AABB
		for other: AABB in taken:
			check(not box.grow(-0.001).intersects(other), "%s overlaps nothing" % product.id)
		check(absf(box.get_center().x) + box.size.x * 0.5 < ShoppingBasket.ROOM.x * 0.5 + 0.001 and box.end.y <= ShoppingBasket.ROOM.y + 0.001, "%s is inside" % product.id)
		taken.append(box)
	check(taken.size() >= 4, "%d different things fit at once" % taken.size())
	check(too_big < 8, "nearly everything fits a basket by itself (%d don't)" % too_big)


func _own_hands() -> void:
	await stand(OPEN_FLOOR, OPEN_FLOOR + Vector3(0.0, 1.5, -3.0))
	player.hands.take(Product.create(load("res://data/products/cola.tres") as ProductData))
	await wait(0.8)
	for each: ClerkBody in [player.own_body, player.body]:
		var gap: float = each.get_palm("R").distance_to(player.hands.held.global_transform * player.hands.held.get_grips()[0])
		check(gap < 0.08, "%s holds what it carries (%.2f m off)" % [each.name, gap])
	player.hands.discard()
	Input.action_press("crouch")
	await wait(0.8)
	var foot: Vector3 = player.body._skeleton.global_transform * player.body._skeleton.get_bone_global_pose(player.body._bone(&"FootL")).origin
	check(player.body.crouch > 0.5 and foot.y > -0.1 and foot.y < 0.25, "crouching bends the knees and leaves the feet on the floor (%.2f)" % foot.y)
	Input.action_release("crouch")
	await wait(0.4)
