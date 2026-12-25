extends TestSuite
## Shelves, cartons, the bin and the mop, worked with the player's own hands.


func run() -> void:
	speed_up(2.0)
	_check_store()
	await _take_and_return()
	await _restock()
	await _carton_life()
	await _swap_kinds()
	await _spill()
	await _repeat_use()


func _check_store() -> void:
	var shelves: Array[ProductShelf] = stock.get_shelves()
	check(shelves.size() > 60, "plenty of shelves: %d" % shelves.size())
	var ids: Dictionary[StringName, bool] = {}
	for shelf: ProductShelf in shelves:
		check(not ids.has(shelf.shelf_id), "shelf id %s is unique" % shelf.shelf_id)
		ids[shelf.shelf_id] = true
		check(shelf.product != null, "%s sells something" % shelf.shelf_id)
		if shelf.product == null:
			continue
		check(shelf.get_capacity() > 0 and shelf.stock <= shelf.get_capacity(), "%s within capacity" % shelf.shelf_id)
		for slot: Vector3 in shelf._slots:
			var half: Vector3 = shelf.product.size * 0.5
			var is_inside: bool = (
				absf(slot.x) + half.x < shelf.space.x * 0.5 + 0.02
				and slot.z + half.z < shelf.space.z + 0.01 and slot.z - half.z > -0.01
				and slot.y + shelf.product.size.y < shelf.space.y + 0.01
			)
			if not is_inside:
				check(false, "%s in %s sticks out" % [shelf.product.id, shelf.shelf_id])
				break
	var boxes: Array[StockBox] = stock.get_boxes()
	check(boxes.size() >= 24, "%d cartons in the storage room" % boxes.size())
	for box: StockBox in boxes:
		check(box.title.text.begins_with(box.product.display_name.to_upper()), "%s carton says so" % box.product.id)
		check(box.global_position.z < -8.9, "%s carton is in the storage room" % box.product.id)


func _shelf(needs: Callable) -> ProductShelf:
	for shelf: ProductShelf in stock.get_shelves():
		if shelf.door == null and shelf.shelf_type == &"dry" and shelf.position.y > 0.6 and needs.call(shelf):
			return shelf
	return null


func _face(shelf: ProductShelf) -> void:
	var front: Vector3 = shelf.get_front().origin
	await stand(shelf.get_stand_point() + Vector3.UP * 0.02, Vector3(front.x, front.y + 0.06, front.z))


func _take_and_return() -> void:
	var shelf: ProductShelf = _shelf(func(s: ProductShelf) -> bool: return s.stock > 2 and s.stock < s.get_capacity())
	var before: int = shelf.stock
	await _face(shelf)
	check(target() != null and target().get_parent() == shelf, "the shelf can be aimed at")
	check(target() != null and target().get_prompt().contains(shelf.product.display_name), "the prompt names the product")
	await press_interact()
	check(shelf.stock == before - 1 and player.hands.held is Product, "taking one lowers the shelf by one")
	await _face(shelf)
	await press_interact()
	check(shelf.stock == before and player.hands.held == null, "putting it back raises it again")


func _restock() -> void:
	var shelf: ProductShelf = _shelf(func(s: ProductShelf) -> bool: return s.product.box_quantity >= 6)
	var product: ProductData = shelf.product
	shelf.assign(product, 0)
	check(shelf._tag.text.contains("SOLD OUT"), "an empty shelf says so")
	var box: StockBox = StockBox.create(product, product.box_quantity)
	box.release(store, Transform3D(Basis.IDENTITY, Vector3(-3.9, 0.05, -2.0)))
	var total: int = count_units(product)
	await wait_physics(2)
	player.hands.take(box)
	check(player.hands.held == box, "a full carton can be carried")
	check(player.hands.get_speed_scale() < 1.0, "and slows the player down")
	await stand(shelf.get_stand_point() + Vector3.UP * 0.02, shelf.global_position + Vector3.UP * 0.1)
	check(player._prompt.contains("Restock"), "prompt offers to restock: '%s'" % player._prompt)
	var weight: float = box.get_weight()
	Input.action_press("interact")
	await press_interact()
	check(box.is_open, "the first press opens the carton")
	await wait_until(func() -> bool: return box.quantity == 0 or shelf.stock == shelf.get_capacity(), 8.0)
	Input.action_release("interact")
	check(shelf.stock == mini(product.box_quantity, shelf.get_capacity()), "holding the key fills the shelf: %d of %d" % [shelf.stock, shelf.get_capacity()])
	check(box.quantity == product.box_quantity - shelf.stock, "the carton holds what is left: %d" % box.quantity)
	check(box.get_weight() < weight, "and weighs less")
	check(count_units(product) == total, "nothing lost or invented: %d, %d" % [count_units(product), total])
	player.hands.discard()
	await wait_physics(2)


func _carton_life() -> void:
	var product: ProductData = load("res://data/products/cola.tres") as ProductData
	var box: StockBox = StockBox.create(product, 2)
	var before: int = (store.get_node("NavGrid") as NavGrid)._clutter.size()
	box.release(store, Transform3D(Basis.IDENTITY, Vector3(-3.9, 0.05, -2.9)))
	await stand(Vector3(-3.9, 0.05, -1.8), Vector3(-3.9, 0.15, -2.9))
	check(target() == box.interactable, "a carton on the floor can be aimed at")
	player._try_alt_interact()
	check(box.is_open and box.contents.visible, "the second key opens it where it stands")
	await press_interact()
	check(player.hands.held is Product and box.quantity == 1, "an open carton hands out single units")
	await stand(Vector3(-3.9, 0.05, -1.8), Vector3(-3.9, 0.15, -2.9))
	await press_interact()
	check(player.hands.held == null and box.quantity == 2, "and takes them back")
	await press_interact()
	player.hands.discard()
	await wait_physics(2)
	await press_interact()
	player.hands.discard()
	await wait_physics(2)
	check(box.quantity == 0 and box.title.text.contains("EMPTY"), "an empty carton says so")
	await press_interact()
	check(player.hands.held == box, "an empty carton is picked up whole")
	player.hands.turn_item()
	check(not is_zero_approx(box.turn), "it can be turned")
	player.hands.drop()
	await wait(1.5)
	check(box.global_position.y < 0.1 and box.linear_velocity.length() < 0.05, "a dropped carton lands and rests")
	check((store.get_node("NavGrid") as NavGrid)._clutter.size() > before, "people will walk around it")
	player.hands.take(box)
	var bin: Bin = store.get_node("Bins/ShopBin") as Bin
	var pay: int = ShiftManager.paycheck
	bin._on_item_used(box, player)
	await wait_physics(2)
	check(ShiftManager.paycheck == pay + Bin.CARTON_PAY and player.hands.held == null, "the bin takes it, for a dollar")
	check((store.get_node("NavGrid") as NavGrid)._clutter.size() == before, "and the floor is clear")


func _swap_kinds() -> void:
	var cold: ProductData = load("res://data/products/milk.tres") as ProductData
	var shelf: ProductShelf = _shelf(func(s: ProductShelf) -> bool: return s.stock > 0)
	check(not shelf.accepts(cold), "milk is refused by a dry shelf")
	var count: int = shelf.stock
	check(not shelf.add_unit(cold) and shelf.stock == count, "and changes nothing")
	var other: ProductData = null
	for product: ProductData in ProductData.load_all():
		if product != shelf.product and shelf.fits(product):
			other = product
	check(not shelf.accepts(other), "a stocked shelf keeps to one kind")
	shelf.assign(shelf.product, 0)
	check(shelf.accepts(other) and shelf.add_unit(other) and shelf.product == other, "an empty one takes on whatever fits")


func _spill() -> void:
	Spill.make(store, Vector3(-3.9, 0.1, -2.6))
	await wait_physics(3)
	var spill: Spill = get_tree().get_first_node_in_group(Spill.GROUP) as Spill
	check(spill != null, "a spill appears")
	var mop: Mop = store.get_node("Storage/Mop") as Mop
	player.hands.take(mop)
	await stand(Vector3(-3.9, 0.05, -1.5), spill.global_position)
	check(player._prompt.contains("Mop"), "the mop works on it: '%s'" % player._prompt)
	Input.action_press("interact")
	var pay: int = ShiftManager.paycheck
	await press_interact()
	await wait_until(func() -> bool: return get_tree().get_nodes_in_group(Spill.GROUP).is_empty(), 5.0)
	Input.action_release("interact")
	check(not is_instance_valid(spill) and ShiftManager.paycheck == pay + Spill.CLEAN_PAY, "holding the key cleans it up")
	player.hands.drop()
	await wait_physics(4)


## The same shelf, two hundred times over.
func _repeat_use() -> void:
	speed_up(4.0)
	var shelf: ProductShelf = _shelf(func(s: ProductShelf) -> bool: return s.stock > 1 and s.stock < s.get_capacity())
	var before: int = shelf.stock
	await _face(shelf)
	for i: int in 100:
		player._try_interact()
		if player.hands.held == null:
			check(false, "could still take one, time %d: %s at %s, found %s, stock %d, prompt '%s'" % [
				i, player.ray.get_collider(), shelf.to_local(player.ray.get_collision_point()),
				ProductShelf.find_at(get_tree(), player.ray.get_collision_point()), shelf.stock, player._prompt
			])
			break
		await wait_physics(2)
		player._try_interact()
		if player.hands.held != null:
			check(false, "could put it back, time %d: %s at %s, prompt '%s', action '%s'" % [
				i, player.ray.get_collider(), shelf.to_local(player.ray.get_collision_point()), player._prompt,
				target().get_item_prompt(player.hands.held) if target() != null else "no target"
			])
			break
		await wait_physics(2)
	check(shelf.stock == before and player.hands.held == null, "a hundred times in and out leaves %d, had %d" % [shelf.stock, before])
