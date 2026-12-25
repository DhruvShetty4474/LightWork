extends TestSuite
## Every product: picked up, used, dropped, thrown, put down, and at rest afterwards.

const FLOOR_SPOT: Vector3 = Vector3(-3.9, 0.0, -2.2)
## How high the ground is under the canopy.
const FORECOURT: float = -0.12


func run() -> void:
	speed_up(4.0)
	var products: Array[ProductData] = ProductData.load_all()
	check(products.size() >= 50, "at least 50 products, found %d" % products.size())
	for product: ProductData in products:
		_check_data(product)
	await _drop_all(products)
	await stand(Vector3(-3.9, 0.05, -1.9), Vector3(-3.9, 0.0, -3.3))
	for product: ProductData in products:
		await _handle(product)
	await _place_in_a_crowd(products)


func _check_data(product: ProductData) -> void:
	var bounds: AABB = product.mesh.get_aabb()
	check(bounds.size.distance_to(product.size) < 0.03, "%s is as big as it says: %s, %s" % [product.id, bounds.size, product.size])
	check(absf(bounds.position.y) < 0.006, "%s stands on its origin (%.3f)" % [product.id, bounds.position.y])
	check(product.mesh.get_faces().size() / 3 != 12, "%s is not a plain box" % product.id)
	check(product.price > 0 and product.weight > 0.0 and not product.description.is_empty(), "%s has its details" % product.id)
	check(
		stock.get_shelves().any(func(shelf: ProductShelf) -> bool: return shelf.fits(product)),
		"%s fits on some shelf" % product.id
	)
	for verb: String in ["drop_", "pick_", "place_"]:
		check(AudioManager.has_sound(StringName(verb + product.handling)), "%s%s exists" % [verb, product.handling])


func _drop_all(products: Array[ProductData]) -> void:
	var items: Array[Product] = []
	for i: int in products.size():
		var item: Product = Product.create(products[i])
		var spot: Vector3 = Vector3(-6.4 + (i % 13) * 0.45, 0.6, 9.4 + floori(i / 13.0) * 0.6)
		item.release(store, Transform3D(Basis(Vector3.UP, i * 0.7), spot))
		items.append(item)
	await wait(4.0)
	for i: int in items.size():
		if not is_instance_valid(items[i]):
			check(products[i].is_fragile, "%s only breaks if fragile" % products[i].id)
			continue
		var item: Product = items[i]
		check(item.linear_velocity.length() < 0.05, "%s at rest after 4 s (%.2f m/s)" % [products[i].id, item.linear_velocity.length()])
		check(absf(_lowest(item) - FORECOURT) < 0.03, "%s lies on the ground (%.3f)" % [products[i].id, _lowest(item)])
		item.queue_free()
	for spill: Node in get_tree().get_nodes_in_group(Spill.GROUP):
		spill.queue_free()


## How high the lowest point of its real mesh is.
func _lowest(item: Carryable) -> float:
	var lowest: float = INF
	for point: Vector3 in (item.get_node("Mesh") as MeshInstance3D).mesh.get_faces():
		lowest = minf(lowest, (item.global_transform * point).y)
	return lowest


func _handle(product: ProductData) -> void:
	var item: Product = Product.create(product)
	item.release(store, Transform3D(Basis.IDENTITY, FLOOR_SPOT + Vector3(0.0, 0.02, -1.0)))
	await wait_physics(3)
	check(player.hands.take(item) and item.is_held, "%s can be picked up" % product.id)
	await wait_physics(2)
	check(player.hands._spot != null, "%s has room on an empty floor" % product.id)
	await press_interact()
	check(not item.is_held and player.hands.held == null, "%s is put down" % product.id)
	await wait_physics(30)
	check(item.global_basis.y.y > 0.97, "%s stands up when placed (%.2f)" % [product.id, item.global_basis.y.y])
	player.hands.take(item)
	var pay: int = ShiftManager.paycheck
	if not product.use_verb().is_empty():
		player.hands.use_item()
		await wait(product.use_seconds + 0.2)
		if product.uses == 1:
			check(player.hands.held == null and ShiftManager.paycheck == pay - product.price, "%s is used up and charged" % product.id)
			for spill: Node in get_tree().get_nodes_in_group(Spill.GROUP):
				spill.queue_free()
			await wait_physics(2)
			return
		check(item.uses_left == product.uses - 1, "%s is part used" % product.id)
	player.hands.throw()
	check(item.linear_velocity.length() > 2.0, "%s is thrown" % product.id)
	await wait(2.5)
	if is_instance_valid(item):
		check(item.global_position.y > -0.05 and item.global_position.y < 2.0, "%s stays in the building (%s)" % [product.id, item.global_position])
		check(item.global_position.z > -7.2 and item.global_position.z < 0.1, "%s didn't go through a wall" % product.id)
		item.queue_free()
	for spill: Node in get_tree().get_nodes_in_group(Spill.GROUP):
		spill.queue_free()
	await wait_physics(2)


## Twenty things put down at the same point find twenty places.
func _place_in_a_crowd(products: Array[ProductData]) -> void:
	var placed: Array[Product] = []
	for i: int in 20:
		var item: Product = Product.create(products[i * 2])
		var spot: Variant = Placement.find_spot(store.get_world_3d(), item, FLOOR_SPOT, 0.0, 14)
		check(spot != null, "room for %s in a crowd" % item.data.id)
		if spot == null:
			item.free()
			continue
		item.release(store, spot as Transform3D)
		placed.append(item)
		await wait_physics(2)
	await wait(1.0)
	for item: Product in placed:
		check(item.global_basis.y.y > 0.97, "%s still upright in a crowd (%.2f, %s)" % [item.data.id, item.global_basis.y.y, item.global_position])
