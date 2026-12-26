class_name NpcHands
extends Node3D
## What a customer or entity is carrying: one real product in the right hand and a basket in the left.

const BASKET: PackedScene = preload("res://assets/models/station/basket.glb")
const BAG: PackedScene = preload("res://assets/models/station/paper_bag.glb")
const BASKET_SCALE: float = 1.2
const BAG_DROP: float = 0.36

var held: Product
var goods: Array[Product] = []

var _right: BoneAttachment3D
var _left: BoneAttachment3D
var _item_holder: Node3D = Node3D.new()
var _load_holder: Node3D = Node3D.new()
var _load_drop: float = ShoppingBasket.HANDLE
var _packed: Array[AABB] = []


func setup(visual: EntityVisual) -> void:
	_right = visual.attach(&"ForeR")
	_left = visual.attach(&"ForeL")
	for holder: Node3D in [_item_holder, _load_holder]:
		holder.top_level = true
		add_child(holder)


# Things hang straight down from a hand, whatever the arm is doing.
func _process(_delta: float) -> void:
	var facing: Basis = Basis(Vector3.UP, global_rotation.y)
	if held != null and is_instance_valid(held):
		var palm: Vector3 = _palm(_right, 1.0)
		_item_holder.global_transform = Transform3D(facing, palm - Vector3.UP * held.get_size().y * 0.5)
	if _load_holder.get_child_count() > 0:
		_load_holder.global_transform = Transform3D(
			facing.rotated(Vector3.UP, PI * 0.5), _palm(_left, -1.0) - Vector3.UP * _load_drop
		)


func hold(item: Product) -> void:
	held = item
	item.hold(_item_holder)
	_set_layers(item)


## Lets go of the item in the hand and returns it, still outside the world.
func let_go() -> Product:
	var item: Product = held
	held = null
	return item


## Moves the held item into the basket.
func put_in_basket() -> void:
	if held == null:
		return
	if goods.is_empty():
		var basket: Node3D = BASKET.instantiate() as Node3D
		basket.scale = Vector3.ONE * BASKET_SCALE
		_load_holder.add_child(basket)
		_load_drop = ShoppingBasket.HANDLE
		_packed.clear()
	var item: Product = let_go()
	goods.append(item)
	item.hold(_load_holder)
	var spot: Array = ShoppingBasket.pack(item.get_size(), _packed)
	if spot.is_empty():
		# Too big for a basket, or one thing too many: it sticks out at the top.
		item.transform = Transform3D(Basis(Vector3.UP, 0.4 * goods.size()), Vector3.UP * ShoppingBasket.FLOOR)
	else:
		item.transform = spot[0] as Transform3D
		_packed.append(spot[1] as AABB)
	_set_layers(_load_holder)


## Empties the basket for the counter.
func take_goods() -> Array[Product]:
	var out: Array[Product] = goods.duplicate()
	goods.clear()
	_clear_load(out)
	return out


func carry_bag() -> void:
	_clear_load([])
	_load_drop = BAG_DROP
	_load_holder.add_child(BAG.instantiate())


## Everything it had falls where it stands.
func drop_all(world: Node) -> void:
	var items: Array[Product] = take_goods()
	if held != null:
		items.append(let_go())
	for i: int in items.size():
		var offset: Vector3 = Vector3(randf_range(-0.25, 0.25), 0.75 + i * 0.12, randf_range(-0.25, 0.25))
		items[i].is_reserved = false
		items[i].release(world, Transform3D(Basis.IDENTITY, global_position + offset), Vector3.DOWN * 0.3)


func _clear_load(keep: Array[Product]) -> void:
	for child: Node in _load_holder.get_children():
		if not child is Product or not keep.has(child as Product):
			child.queue_free()


func _palm(arm: BoneAttachment3D, side: float) -> Vector3:
	if arm == null:
		return global_position + global_basis * Vector3(0.25 * side, 0.95, -0.25)
	var skeleton: Skeleton3D = arm.get_parent() as Skeleton3D
	return skeleton.global_transform * ClerkBody.palm_of(skeleton, arm.bone_idx, side)


## Something the cameras can't see doesn't carry floating shopping either.
func _set_layers(node: Node3D) -> void:
	var entity: Entity = owner as Entity
	entity.visual.match_layers(node)
