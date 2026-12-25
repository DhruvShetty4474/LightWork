class_name StoreStock
extends Node3D
## Fills the shelves and the storage room at the start of a session, and answers questions about stock.

const GROUP: StringName = &"store_stock"
const BOX_YAW_SLOP: float = 0.06

## Boxes stand on every marker in this group, best sellers first.
@export var box_spot_group: StringName = &"box_spots"
## Where boxes of chilled and frozen products stand instead.
@export var cold_spot_group: StringName = &"cold_box_spots"

## Shelves somebody is walking to or standing at.
var _claims: Dictionary[ProductShelf, Node] = {}


func _ready() -> void:
	add_to_group(GROUP)
	EventBus.shift_started.connect(_on_shift_started)


static func find(tree: SceneTree) -> StoreStock:
	return tree.get_first_node_in_group(GROUP) as StoreStock


func get_shelves() -> Array[ProductShelf]:
	var shelves: Array[ProductShelf] = []
	shelves.assign(get_tree().get_nodes_in_group(ProductShelf.GROUP))
	return shelves


func get_boxes() -> Array[StockBox]:
	var boxes: Array[StockBox] = []
	for node: Node in get_tree().get_nodes_in_group(Carryable.GROUP):
		if node is StockBox:
			boxes.append(node as StockBox)
	return boxes


## A stocked shelf this shopper would go for, or null.
func suggest(profile: CustomerProfile, budget: int, avoid: Array[ProductShelf]) -> ProductShelf:
	var choices: Array[ProductShelf] = []
	var weights: PackedFloat32Array = []
	for shelf: ProductShelf in get_shelves():
		if shelf.stock == 0 or shelf.product.price > budget or avoid.has(shelf) or is_claimed(shelf):
			continue
		choices.append(shelf)
		weights.append(profile.get_demand(shelf.product))
	if choices.is_empty():
		return null
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.randomize()
	return choices[rng.rand_weighted(weights)]


## Any shelf with something entities may touch, closest first when a point is given.
func pick_shelf(near: Vector3 = Vector3.INF, reach: float = INF, needs_stock: bool = true) -> ProductShelf:
	var choices: Array[ProductShelf] = get_shelves().filter(
		func(shelf: ProductShelf) -> bool:
			return (
				shelf.product != null and shelf.product.entities_can_move
				and (shelf.stock > 0 or not needs_stock)
				and (near == Vector3.INF or shelf.global_position.distance_to(near) < reach)
			)
	)
	return null if choices.is_empty() else choices.pick_random() as ProductShelf


func claim(shelf: ProductShelf, who: Node) -> void:
	_claims[shelf] = who


func release(who: Node) -> void:
	for shelf: ProductShelf in _claims.keys():
		if _claims[shelf] == who or not is_instance_valid(_claims[shelf]):
			_claims.erase(shelf)


func is_claimed(shelf: ProductShelf) -> bool:
	return _claims.has(shelf) and is_instance_valid(_claims[shelf])


func _on_shift_started() -> void:
	_claims.clear()
	var plan: SessionPlan = ShiftManager.plan
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = plan.seed_value
	var by_type: Dictionary[StringName, Array] = {}
	for shelf: ProductShelf in get_shelves():
		if not by_type.has(shelf.shelf_type):
			by_type[shelf.shelf_type] = []
		by_type[shelf.shelf_type].append(shelf)
	for type: StringName in by_type:
		_fill(by_type[type], plan, rng)
	_deliver_boxes(plan, rng)


## Every product gets a shelf, then the popular ones spread out.
func _fill(shelves: Array, plan: SessionPlan, rng: RandomNumberGenerator) -> void:
	var waiting: Array[ProductData] = []
	var stocked: Array[ProductData] = []
	for product: ProductData in plan.products:
		if product.shelf_type == (shelves[0] as ProductShelf).shelf_type:
			waiting.append(product)
	stocked.assign(waiting)
	# The fussiest shelves choose first, or tall things would find no room.
	shelves.sort_custom(func(a: ProductShelf, b: ProductShelf) -> bool: return _count_fits(a, stocked) < _count_fits(b, stocked))
	for shelf: ProductShelf in shelves:
		var options: Array[ProductData] = waiting.filter(_suits.bind(shelf))
		if options.is_empty():
			options = stocked.filter(_suits.bind(shelf))
		if options.is_empty():
			continue
		var weights: PackedFloat32Array = []
		for option: ProductData in options:
			# Tall products can only go in a few places, so they go first.
			weights.append(option.buy_weight * (6.0 if option.size.y > 0.4 else 1.0))
		var chosen: ProductData = options[rng.rand_weighted(weights)]
		waiting.erase(chosen)
		shelf.assign(chosen, 0)
		var share: float = rng.randf_range(plan.shift.min_shelf_fill, plan.shift.max_shelf_fill)
		if rng.randf() < plan.shift.empty_shelf_chance:
			share = 0.0
		shelf.assign(chosen, roundi(shelf.get_capacity() * share))


func _count_fits(shelf: ProductShelf, products: Array[ProductData]) -> int:
	return products.filter(_suits.bind(shelf)).size()


func _suits(product: ProductData, shelf: ProductShelf) -> bool:
	return shelf.fits(product) and (shelf.only_handling == &"" or product.handling == shelf.only_handling)


func _deliver_boxes(plan: SessionPlan, rng: RandomNumberGenerator) -> void:
	for box: StockBox in get_boxes():
		box.queue_free()
	var chilled: Array[ProductData] = plan.products.filter(_is_chilled)
	var others: Array[ProductData] = plan.products.filter(func(product: ProductData) -> bool: return not _is_chilled(product))
	_put_boxes(chilled, get_tree().get_nodes_in_group(cold_spot_group), plan, rng)
	_put_boxes(others, get_tree().get_nodes_in_group(box_spot_group), plan, rng)


func _is_chilled(product: ProductData) -> bool:
	return product.shelf_type == &"cold" or product.shelf_type == &"frozen"


func _put_boxes(products: Array[ProductData], spots: Array[Node], plan: SessionPlan, rng: RandomNumberGenerator) -> void:
	products.sort_custom(func(a: ProductData, b: ProductData) -> bool: return a.buy_weight > b.buy_weight)
	for i: int in spots.size():
		if products.is_empty():
			return
		# One box of everything, then second boxes of whatever sells.
		var product: ProductData = products[i % products.size()]
		var share: float = rng.randf_range(plan.shift.min_box_fill, 1.0)
		var box: StockBox = StockBox.create(product, ceili(product.box_quantity * share))
		var spot: Node3D = spots[i] as Node3D
		box.release(self, spot.global_transform.rotated_local(Vector3.UP, rng.randf_range(-BOX_YAW_SLOP, BOX_YAW_SLOP)))
		# They were stacked properly. No need to simulate the settling.
		box.sleeping = true
