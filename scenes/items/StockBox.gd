class_name StockBox
extends Carryable
## A labelled carton of one product. Carry it to a shelf and unpack it there.

const SCENE: PackedScene = preload("res://scenes/items/StockBox.tscn")
const SIZE: Vector3 = Vector3(0.38, 0.26, 0.29)
const EMPTY_WEIGHT: float = 0.4
## Columns and rows of units visible in an open box.
const GRID: Vector2i = Vector2i(4, 3)
const ATLAS_CELLS: float = 8.0
## The front of the packaging fills this much of its cell.
const LABEL_WIDTH: float = 0.746
const LABEL_MATERIAL: StandardMaterial3D = preload("res://assets/materials/products.tres")
## Units to unpack for each dollar earned.
const UNITS_PER_DOLLAR: int = 4

@export var product: ProductData
@export var quantity: int = 12
@export var capacity: int = 12

var is_open: bool = false
## Units that came from the supplier. Only unpacking those earns anything.
var delivered_units: int = 0

@onready var closed_model: Node3D = $Closed
@onready var open_model: Node3D = $Open
@onready var title: Label3D = $Title
@onready var picture: MeshInstance3D = $Picture
@onready var contents: MultiMeshInstance3D = $Contents


static func create(new_product: ProductData, amount: int) -> StockBox:
	var box: StockBox = SCENE.instantiate() as StockBox
	box.product = new_product
	box.capacity = new_product.box_quantity
	box.quantity = clampi(amount, 0, box.capacity)
	box.delivered_units = box.quantity
	return box


func _ready() -> void:
	super()
	interactable.item_prompt = _describe_item
	interactable.alt_interacted.connect(func(_player: Node3D) -> void: set_open(not is_open))
	interactable.item_used.connect(_on_item_used)
	contents.multimesh = MultiMesh.new()
	contents.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	contents.multimesh.mesh = product.mesh
	contents.multimesh.instance_count = GRID.x * GRID.y
	for i: int in GRID.x * GRID.y:
		var cell: Vector2 = Vector2(i % GRID.x, floori(float(i) / GRID.x))
		contents.multimesh.set_instance_transform(i, _pack_spot(cell))
	picture.material_override = _make_label()
	sleeping_state_changed.connect(_on_sleeping_state_changed)
	_refresh()


func _exit_tree() -> void:
	_clear_way()


func hold(hand: Node3D) -> void:
	_clear_way()
	super(hand)


## People walk around a carton left on the floor.
func _on_sleeping_state_changed() -> void:
	var grid: NavGrid = get_tree().get_first_node_in_group(NavGrid.GROUP) as NavGrid
	if grid != null and sleeping and not is_held:
		grid.add_clutter(self, SIZE.x * 0.5)
	else:
		_clear_way()


func _clear_way() -> void:
	if not is_inside_tree():
		return
	var grid: NavGrid = get_tree().get_first_node_in_group(NavGrid.GROUP) as NavGrid
	if grid != null:
		grid.remove_clutter(self)


func get_label() -> String:
	return "%s box" % product.display_name


func get_size() -> Vector3:
	return SIZE


func get_grips() -> Array[Vector3]:
	return [Vector3(SIZE.x * 0.5 + 0.01, 0.1, 0.0), Vector3(-SIZE.x * 0.5 - 0.01, 0.1, 0.0)]


func get_sound() -> StringName:
	return &"carton"


func get_use_prompt() -> String:
	return "Close box" if is_open else "Open box"


func use(_player: Player) -> void:
	set_open(not is_open)


func set_open(open: bool) -> void:
	if open == is_open:
		return
	is_open = open
	AudioManager.play_at(&"box_open" if open else &"box_close", global_position)
	_refresh()


func remove_units(amount: int) -> void:
	quantity = maxi(quantity - amount, 0)
	_refresh()
	EventBus.box_changed.emit(self)


## One unit goes onto a shelf.
func unpack() -> void:
	remove_units(1)
	if delivered_units > 0:
		delivered_units -= 1
		if delivered_units % UNITS_PER_DOLLAR == 0:
			EventBus.chore_completed.emit(&"restock", 1)


func _make_label() -> Material:
	var label: StandardMaterial3D = LABEL_MATERIAL.duplicate() as StandardMaterial3D
	label.uv1_scale = Vector3(LABEL_WIDTH / ATLAS_CELLS, 1.0 / ATLAS_CELLS, 1.0)
	label.uv1_offset = Vector3(
		product.label_cell % int(ATLAS_CELLS) / ATLAS_CELLS,
		floorf(product.label_cell / ATLAS_CELLS) / ATLAS_CELLS, 0.0
	)
	return label


## Units scale to fit, whatever the product, so the box always reads as full of the real thing.
func _pack_spot(cell: Vector2) -> Transform3D:
	var room: Vector3 = Vector3((SIZE.x - 0.03) / GRID.x, SIZE.y - 0.03, (SIZE.z - 0.03) / GRID.y)
	var fit: float = minf(minf(room.x / product.size.x, room.z / product.size.z) * 0.96, 1.0)
	fit = minf(fit, room.y / product.size.y)
	return Transform3D(Basis.from_scale(Vector3.ONE * fit), Vector3(
		(cell.x - (GRID.x - 1) * 0.5) * room.x, SIZE.y - 0.03 - product.size.y * fit, (cell.y - (GRID.y - 1) * 0.5) * room.z
	))


func _refresh() -> void:
	mass = EMPTY_WEIGHT + quantity * product.weight
	closed_model.visible = not is_open
	open_model.visible = is_open
	contents.visible = is_open
	contents.multimesh.visible_instance_count = ceili(float(quantity) / capacity * GRID.x * GRID.y)
	title.text = "%s\n%s" % [product.display_name.to_upper(), "EMPTY" if quantity == 0 else "%d of %d" % [quantity, capacity]]
	interactable.prompt_text = "Pick up %s   (%s)" % [get_label(), "empty" if quantity == 0 else "%d left" % quantity]
	interactable.alt_prompt_text = "Close" if is_open else "Open"
	if is_open and quantity > 0:
		interactable.prompt_text = "Take one %s   (%d left)" % [product.display_name, quantity]


func _describe_item(item: Carryable) -> String:
	var unit: Product = item as Product
	if unit != null and is_open and unit.data == product and unit.is_intact() and quantity < capacity:
		return "Put %s in the box" % product.display_name
	return ""


func _on_item_used(_item: Carryable, player: Node3D) -> void:
	quantity += 1
	_refresh()
	AudioManager.play_at(&"place_" + product.handling, global_position)
	(player as Player).hands.discard()


## An open box hands out one unit at a time. Closed or empty, the whole box is picked up.
func offer(player: Player) -> bool:
	if not is_open or quantity == 0:
		return false
	remove_units(1)
	player.hands.take(Product.create(product))
	return true
