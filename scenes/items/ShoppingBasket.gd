class_name ShoppingBasket
extends Carryable
## A shop basket. Hangs from the left hand, which leaves the right one free to fill it.

const SCENE: PackedScene = preload("res://scenes/items/ShoppingBasket.tscn")
const SIZE: Vector3 = Vector3(0.41, 0.21, 0.29)
const EMPTY_WEIGHT: float = 0.5
## Height of the handle above the base.
const HANDLE: float = 0.36
const FLOOR: float = 0.012
## Room for goods: across, up to under the handle, and deep.
const ROOM: Vector3 = Vector3(0.34, 0.33, 0.23)
const STEP: float = 0.02
const DROP_SECONDS: float = 0.28

## What is in it and the room each thing takes up, oldest first.
var _goods: Dictionary[Product, AABB] = {}


static func create() -> ShoppingBasket:
	return SCENE.instantiate() as ShoppingBasket


## Finds room among things already packed, as low down as possible and on its side if need be.
## Returns [Transform3D, AABB], or an empty array when it doesn't fit.
static func pack(size: Vector3, taken: Array[AABB]) -> Array:
	var best: Array = []
	var lowest: float = ROOM.y
	for turn: Basis in [
		Basis.IDENTITY, Basis(Vector3.UP, PI * 0.5), Basis(Vector3.RIGHT, PI * 0.5),
		Basis(Vector3.BACK, PI * 0.5), Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.RIGHT, PI * 0.5),
	]:
		var extent: Vector3 = (turn * size).abs()
		var spare: Vector3 = ROOM - extent
		if spare.x < 0.0 or spare.y < 0.0 or spare.z < 0.0:
			continue
		for column: int in int(spare.x / STEP) + 1:
			for row: int in int(spare.z / STEP) + 1:
				var box: AABB = AABB(Vector3(column * STEP - ROOM.x * 0.5, FLOOR, row * STEP - ROOM.z * 0.5), extent)
				for other: AABB in taken:
					if (
						box.position.x < other.end.x and other.position.x < box.end.x
						and box.position.z < other.end.z and other.position.z < box.end.z
					):
						box.position.y = maxf(box.position.y, other.end.y + 0.001)
				if box.end.y < lowest - 0.001:
					lowest = box.end.y
					best = [Transform3D(turn, box.get_center() - turn * Vector3.UP * size.y * 0.5), box]
	return best


func _ready() -> void:
	super()
	interactable.item_prompt = _describe_item
	interactable.item_used.connect(_on_item_used)
	interactable.alt_interacted.connect(_on_alt_interacted)
	_refresh()


func get_label() -> String:
	return "basket"


func get_size() -> Vector3:
	return SIZE


func get_sound() -> StringName:
	return &"small"


func get_grips() -> Array[Vector3]:
	return [Vector3.UP * HANDLE]


func get_count() -> int:
	return _goods.size()


func fits(item: Product) -> bool:
	return not pack(item.get_size(), _goods.values()).is_empty()


## Lowers something in. Returns false when there is no room for it.
func put(item: Product, from: Transform3D) -> bool:
	var spot: Array = pack(item.get_size(), _goods.values())
	if spot.is_empty():
		return false
	_goods[item] = spot[1] as AABB
	item.hold(self)
	item.global_transform = from
	# In over the rim, not through the side.
	var rest: Transform3D = spot[0] as Transform3D
	var tween: Tween = item.create_tween().set_trans(Tween.TRANS_SINE)
	tween.tween_property(item, "transform", Transform3D(rest.basis, rest.origin + Vector3.UP * 0.2), DROP_SECONDS * 0.65)
	tween.tween_property(item, "transform", rest, DROP_SECONDS * 0.35)
	tween.tween_callback(func() -> void: AudioManager.play_at(&"place_" + item.get_sound(), global_position))
	_refresh()
	return true


## The last thing that went in, still held by nobody. Null when empty.
func take_out() -> Product:
	if _goods.is_empty():
		return null
	var item: Product = _goods.keys()[-1] as Product
	_goods.erase(item)
	_refresh()
	return item


func peek() -> Product:
	return null if _goods.is_empty() else _goods.keys()[-1] as Product


func _refresh() -> void:
	mass = EMPTY_WEIGHT
	for item: Product in _goods:
		mass += item.get_weight()
	interactable.prompt_text = "Pick up basket" + ("" if _goods.is_empty() else "   (%d in it)" % _goods.size())
	interactable.alt_prompt_text = "" if _goods.is_empty() else "Take out %s" % peek().get_label()


func _describe_item(item: Carryable) -> String:
	if not item is Product:
		return ""
	return "Put %s in the basket" % item.get_label() if fits(item as Product) else ""


func _on_item_used(_item: Carryable, player: Node3D) -> void:
	(player as Player).hands.stow_in(self)


func _on_alt_interacted(player: Node3D) -> void:
	(player as Player).hands.take_from(self)
