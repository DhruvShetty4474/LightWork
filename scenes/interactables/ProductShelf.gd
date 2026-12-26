class_name ProductShelf
extends StaticBody3D
## One stretch of shelf that holds one kind of product. The units on it are drawn together,
## and become real objects the moment somebody takes one.

const GROUP: StringName = &"product_shelves"
const GAP: float = 0.012
const EDGE: float = 0.05
const TAG_FONT_SIZE: int = 40
const TAG_COLOR: Color = Color(0.95, 0.95, 0.9)
const TAG_LOW_COLOR: Color = Color(1.0, 0.8, 0.1)

var shelf_id: StringName
var shelf_type: StringName = &"dry"
## Room inside: length, height, depth.
var space: Vector3 = Vector3.ONE
var product: ProductData
var stock: int = 0
## Only stock products handled this way. Empty takes any.
var only_handling: StringName = &""
## The glass door in front of it, if there is one.
var door: Door
## Below this share of its capacity it counts as running low.
var low_share: float = 0.34

var _slots: Array[Vector3] = []
var _units: MultiMeshInstance3D = MultiMeshInstance3D.new()
var _shape: BoxShape3D = BoxShape3D.new()
var _collision: CollisionShape3D = CollisionShape3D.new()
var _tag: Label3D = Label3D.new()
var _interactable: Interactable = Interactable.new()


func setup(id: StringName, type: StringName, room: Vector3, is_lit: bool) -> void:
	shelf_id = id
	name = String(id)
	shelf_type = type
	space = room
	collision_layer = 36  # Interactable + Items
	collision_mask = 0
	add_to_group(GROUP)
	_collision.shape = _shape
	add_child(_collision)
	_units.multimesh = MultiMesh.new()
	_units.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_units.visibility_range_end = 22.0
	_units.layers = RoomLayers.SHOP
	_units.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if is_lit:
		_units.material_override = preload("res://assets/materials/products_lit.tres")
	add_child(_units)
	_tag.position = Vector3(0.0, 0.004, space.z + 0.028)
	_tag.pixel_size = 0.0008
	_tag.font_size = TAG_FONT_SIZE
	_tag.outline_size = 10
	_tag.outline_modulate = Color(0.05, 0.05, 0.05)
	_tag.modulate = TAG_COLOR
	_tag.visibility_range_end = 5.0
	add_child(_tag)
	_interactable.item_prompt = _describe_item
	_interactable.repeat_seconds = 0.22
	_interactable.interacted.connect(_on_interacted)
	_interactable.item_used.connect(_on_item_used)
	add_child(_interactable)
	_refresh()


## The shelf whose space a point is in. Aiming past the stock still means the shelf.
static func find_at(tree: SceneTree, point: Vector3) -> ProductShelf:
	for node: Node in tree.get_nodes_in_group(GROUP):
		var shelf: ProductShelf = node as ProductShelf
		if shelf.global_position.distance_squared_to(point) > 1.5:
			continue
		var inside: Vector3 = shelf.to_local(point)
		if (
			absf(inside.x) < shelf.space.x * 0.5 and inside.y > -EDGE and inside.y < shelf.space.y
			and inside.z > -EDGE and inside.z < shelf.space.z + EDGE
		):
			return shelf
	return null


func get_interactable() -> Interactable:
	return _interactable


func fits(candidate: ProductData) -> bool:
	return candidate.shelf_type == shelf_type and candidate.size.y < space.y and candidate.size.z < space.z


## Whether a unit could be put here right now.
func accepts(candidate: ProductData) -> bool:
	if stock > 0 and product != null:
		return candidate == product and stock < get_capacity()
	return fits(candidate)


func assign(new_product: ProductData, amount: int) -> void:
	product = new_product
	_plan_slots()
	stock = clampi(amount, 0, get_capacity())
	_refresh()


func get_capacity() -> int:
	return _slots.size()


func is_low() -> bool:
	return product != null and stock < get_capacity() * low_share


## Puts one unit on the shelf. An empty shelf takes on whatever it is given.
func add_unit(unit: ProductData) -> bool:
	if not accepts(unit):
		return false
	if product != unit:
		product = unit
		_plan_slots()
	stock += 1
	_refresh()
	EventBus.shelf_changed.emit(self)
	return true


## Takes the front unit and returns it as a real object that isn't in the world yet.
func take_unit() -> Product:
	if stock <= 0:
		return null
	stock -= 1
	_refresh()
	EventBus.shelf_changed.emit(self)
	return Product.create(product)


## The front unit goes over the edge and lands wherever it lands. Returns it, or null when empty.
func knock_off(speed: float) -> Product:
	var from: Transform3D = get_front()
	var item: Product = take_unit()
	if item == null:
		return null
	if door != null:
		door.open()
	var out: Vector3 = global_basis.z.normalized()
	from.origin += out * (space.z - to_local(from.origin).z + item.data.size.z * 0.6) + Vector3.UP * 0.02
	item.release(
		get_tree().current_scene, from,
		(out + global_basis.x * randf_range(-0.4, 0.4)) * speed + Vector3.UP * 0.4 * speed
	)
	return item


## Where the next unit to go is standing.
func get_front() -> Transform3D:
	var slot: Vector3 = _slots[maxi(stock - 1, 0)] if not _slots.is_empty() else Vector3.ZERO
	return global_transform * Transform3D(Basis.IDENTITY, slot)


## Floor position to stand at to reach it.
func get_stand_point() -> Vector3:
	var point: Vector3 = global_position + global_basis.z.normalized() * (space.z + 0.62)
	return Vector3(point.x, 0.0, point.z)


## Rows go in from the back, so that taking one leaves no hole behind the front.
func _plan_slots() -> void:
	_slots.clear()
	var size: Vector3 = product.size
	var across: int = maxi(int((space.x - GAP) / (size.x + GAP)), 1)
	var deep: int = maxi(int((space.z - GAP) / (size.z + GAP)), 1)
	var high: int = clampi(int(space.y / (size.y + 0.002)), 1, 3) if product.is_stackable else 1
	across = mini(across, product.max_stock)
	while across * deep * high > product.max_stock and high > 1:
		high -= 1
	while across * deep * high > product.max_stock and deep > 1:
		deep -= 1
	var pitch: float = minf((space.x - GAP) / across, size.x * 1.7)
	for row: int in deep:
		for level: int in high:
			for column: int in across:
				_slots.append(Vector3(
					(column - (across - 1) * 0.5) * pitch,
					level * (size.y + 0.001),
					space.z - (deep - row - 0.5) * (size.z + GAP)
				))


func _refresh() -> void:
	var multimesh: MultiMesh = _units.multimesh
	if product != null and multimesh.mesh != product.mesh:
		multimesh.instance_count = 0
		multimesh.mesh = product.mesh
	if multimesh.instance_count < _slots.size():
		multimesh.instance_count = _slots.size()
	for i: int in mini(stock, _slots.size()):
		# Nobody lines things up perfectly.
		var wobble: float = sin(i * 12.9898 + position.x * 7.0) * 0.06
		multimesh.set_instance_transform(i, Transform3D(Basis(Vector3.UP, wobble), _slots[i]))
	multimesh.visible_instance_count = stock
	# Solid as far forward as it is stocked. An empty shelf is only its back wall.
	var front: float = 0.05
	var top: float = space.y * 0.8
	if stock > 0:
		front = _slots[stock - 1].z + product.size.z * 0.5
		top = product.size.y
	_shape.size = Vector3(space.x - 0.01, top, front)
	_collision.position = Vector3(0.0, top * 0.5, front * 0.5)
	if product == null:
		_tag.text = ""
		_interactable.prompt_text = ""
		return
	_tag.text = "%s   $%d" % [product.display_name, product.price]
	_tag.modulate = TAG_LOW_COLOR if is_low() else TAG_COLOR
	if stock == 0:
		_tag.text = "SOLD OUT   " + product.display_name
	_interactable.prompt_text = "" if stock == 0 else "Take %s   (%d/%d)" % [
		product.display_name, stock, get_capacity()
	]


func _describe_item(item: Carryable) -> String:
	if item is Product:
		return "Put back %s" % item.get_label() if accepts((item as Product).data) and (item as Product).is_intact() else ""
	var box: StockBox = item as StockBox
	if box == null or box.quantity == 0 or not accepts(box.product):
		return ""
	return "Restock %s   (shelf %d/%d, box %d)" % [
		box.product.display_name, stock if product == box.product else 0,
		get_capacity() if product == box.product else box.product.max_stock, box.quantity
	]


func _on_interacted(player: Node3D) -> void:
	var item: Product = take_unit()
	if item != null:
		(player as Player).hands.take(item)


func _on_item_used(item: Carryable, player: Node3D) -> void:
	if item is Product:
		if add_unit((item as Product).data):
			AudioManager.play_at(&"place_" + item.get_sound(), global_position)
			(player as Player).hands.discard()
		return
	var box: StockBox = item as StockBox
	if not box.is_open:
		box.set_open(true)
	elif add_unit(box.product):
		AudioManager.play_at(&"place_" + box.product.handling, global_position)
		box.unpack()
		EventBus.shelf_restocked.emit(1)
