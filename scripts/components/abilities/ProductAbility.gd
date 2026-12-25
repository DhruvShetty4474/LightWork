class_name ProductAbility
extends EntityAbility
## Does something to the real stock every so often. What it did goes in the diary.

enum Trick {
	KNOCK_OFF,  ## Sweeps things off the nearest shelf.
	THROW,  ## Hurls something at the player.
	SWAP,  ## Exchanges what two shelves hold.
	HIDE,  ## Takes one, and leaves it somewhere it doesn't belong.
	VANISH,  ## Takes one. It is never seen again.
	DUPLICATE,  ## There are more than there were.
	TIDY,  ## Fills a shelf, properly.
	LEAVE,  ## Leaves the same thing behind, every time.
	MOVE_BOX,  ## Drags a carton out of the storage room.
}

@export var trick: Trick = Trick.KNOCK_OFF
## Seconds between one and the next.
@export var min_gap: float = 7.0
@export var max_gap: float = 14.0
## The most it does in one visit.
@export var limit: int = 4
## How far away it can touch things. 0 reaches the whole store.
@export var reach: float = 3.0
@export var amount: int = 1
## What it leaves, for LEAVE.
@export var gift: ProductData
## Written in the diary.
@export var what: String
@export var sound: StringName

var _wait: float = 0.0
var _done: int = 0


func start(_entity: Entity) -> void:
	_rest()
	_wait *= 0.5


func tick(entity: Entity, player: Player, delta: float) -> void:
	if _done >= limit:
		return
	_wait -= delta * maxf(ShiftManager.shift.meddling, 0.0)
	if _wait > 0.0:
		return
	var touched: ProductData = _perform(entity, player)
	if touched == null:
		_wait = 1.0
		return
	_rest()
	_done += 1
	if sound != &"":
		AudioManager.play_at(sound, entity.global_position + Vector3.UP)
	EventBus.entity_meddled.emit(entity.data, what, touched)


func _rest() -> void:
	_wait = randf_range(min_gap, max_gap)


## Returns what it touched, or null when there was nothing to touch.
func _perform(entity: Entity, player: Player) -> ProductData:
	var stock: StoreStock = StoreStock.find(entity.get_tree())
	if stock == null:
		return null
	if trick == Trick.LEAVE:
		var present: Product = Product.create(gift)
		return _set_down(present, entity.get_tree().current_scene, entity.global_position)
	if trick == Trick.MOVE_BOX:
		return _move_box(stock, entity)
	var range_limit: float = reach if reach > 0.0 else INF
	var shelf: ProductShelf = stock.pick_shelf(entity.global_position + Vector3.UP, range_limit, trick != Trick.TIDY)
	if shelf == null:
		return null
	var product: ProductData = shelf.product
	match trick:
		Trick.KNOCK_OFF:
			for i: int in amount:
				shelf.knock_off(randf_range(0.8, 1.8))
		Trick.THROW:
			_throw(shelf, player)
		Trick.SWAP:
			return _swap(shelf, stock)
		Trick.VANISH, Trick.HIDE:
			var item: Product = shelf.take_unit()
			if trick == Trick.VANISH:
				item.free()
			else:
				var spots: Array[Node] = entity.get_tree().get_nodes_in_group(&"browse_spot")
				var spot: Vector3 = (spots.pick_random() as Node3D).global_position
				_set_down(item, entity.get_tree().current_scene, spot)
		Trick.DUPLICATE:
			for i: int in amount:
				if not shelf.add_unit(product):
					_set_down(Product.create(product), entity.get_tree().current_scene, shelf.get_stand_point())
		Trick.TIDY:
			if not shelf.add_unit(product):
				return null
			for i: int in amount - 1:
				shelf.add_unit(product)
	return product


func _throw(shelf: ProductShelf, player: Player) -> void:
	var item: Product = shelf.knock_off(0.5)
	if item == null:
		return
	var to: Vector3 = player.camera.global_position - item.global_position
	# Aimed close enough to hear, not to hit.
	var aim: Vector3 = to.normalized() + Vector3(randf_range(-0.15, 0.15), 0.05, randf_range(-0.15, 0.15))
	item.linear_velocity = aim * clampf(to.length() * 1.6, 3.0, 8.0) + Vector3.UP * 1.5
	item.continuous_cd = true


func _swap(shelf: ProductShelf, stock: StoreStock) -> ProductData:
	var others: Array[ProductShelf] = stock.get_shelves().filter(
		func(other: ProductShelf) -> bool:
			return (
				other != shelf and other.product != null and other.product != shelf.product and other.stock > 0
				and other.fits(shelf.product) and shelf.fits(other.product)
			)
	)
	if others.is_empty():
		return null
	var other: ProductShelf = others.pick_random() as ProductShelf
	var mine: ProductData = shelf.product
	var my_stock: int = shelf.stock
	shelf.assign(other.product, other.stock)
	other.assign(mine, my_stock)
	return mine


func _move_box(stock: StoreStock, entity: Entity) -> ProductData:
	var boxes: Array[StockBox] = stock.get_boxes().filter(
		func(box: StockBox) -> bool: return not box.is_held
	)
	if boxes.is_empty():
		return null
	var box: StockBox = boxes.pick_random() as StockBox
	var ahead: Vector3 = entity.global_position - entity.global_basis.z * 0.9 + entity.global_basis.x * randf_range(-0.5, 0.5)
	var spot: Variant = Placement.find_spot(entity.get_world_3d(), box, Vector3(ahead.x, 0.02, ahead.z), randf() * TAU)
	if spot == null:
		return null
	box.release(box.get_parent(), spot as Transform3D)
	AudioManager.play_at(&"drop_carton", box.global_position)
	return box.product


func _set_down(item: Product, world: Node, near: Vector3) -> ProductData:
	var spot: Variant = Placement.find_spot(
		(world as Node3D).get_world_3d(), item, Vector3(near.x, 0.02, near.z), randf() * TAU
	)
	if spot == null:
		item.free()
		return null
	var product: ProductData = item.data
	item.release(world, spot as Transform3D)
	return product
