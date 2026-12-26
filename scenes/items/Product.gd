class_name Product
extends Carryable
## One real item off the shelves, wherever it has ended up.

const SCENE: PackedScene = preload("res://scenes/items/Product.tscn")
const BREAK_SPEED: float = 3.6
const THINNEST: float = 0.04

var data: ProductData
var uses_left: int = 1
## Set by whoever owns it for now. Using it then calls this instead of picking it up.
var takeover: Callable
## Set while it belongs to a customer or the till.
var is_reserved: bool = false

static var _shapes: Dictionary[StringName, Shape3D] = {}


static func create(product: ProductData) -> Product:
	var item: Product = SCENE.instantiate() as Product
	item.data = product
	item.uses_left = product.uses
	item.mass = maxf(product.weight, 0.05)
	(item.get_node("Mesh") as MeshInstance3D).mesh = product.mesh
	var shape: CollisionShape3D = item.get_node("CollisionShape3D") as CollisionShape3D
	shape.shape = shape_for(product)
	shape.position.y = maxf(product.size.y, 0.0 if product.is_round else THINNEST) * 0.5
	item.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	item.center_of_mass = Vector3.UP * product.size.y * 0.35
	var material: PhysicsMaterial = PhysicsMaterial.new()
	material.friction = product.friction
	material.bounce = product.bounce
	item.physics_material_override = material
	return item


static func shape_for(product: ProductData) -> Shape3D:
	if _shapes.has(product.id):
		return _shapes[product.id]
	var shape: Shape3D
	if product.is_round:
		var cylinder: CylinderShape3D = CylinderShape3D.new()
		cylinder.radius = product.size.x * 0.5
		cylinder.height = product.size.y
		shape = cylinder
	else:
		var box: BoxShape3D = BoxShape3D.new()
		# Paper-thin things would slip through the floor. The extra height is above them.
		box.size = product.size.max(Vector3(0.02, THINNEST, 0.02))
		shape = box
	_shapes[product.id] = shape
	return shape


func get_label() -> String:
	return data.display_name


func get_size() -> Vector3:
	return data.size


func get_sound() -> StringName:
	return data.handling


func get_use_prompt() -> String:
	return data.use_verb()


func _on_interacted(player: Node3D) -> void:
	if takeover.is_valid():
		takeover.call()
	else:
		super(player)


## Goes to the mouth when used.
func is_eaten() -> bool:
	return data.use in [ProductData.Use.EAT, ProductData.Use.ENERGY, ProductData.Use.CALM] and data.category != &"auto"


## Nobody puts a half-eaten sandwich back on the shelf.
func is_intact() -> bool:
	return uses_left == data.uses


func use(player: Player) -> void:
	if data.use_verb().is_empty() or uses_left <= 0:
		return
	uses_left -= 1
	match data.use:
		ProductData.Use.EAT:
			player.eat(0.6)
		ProductData.Use.ENERGY:
			player.boost(40.0)
		ProductData.Use.CALM:
			player.calm(0.4)
		ProductData.Use.BATTERY:
			player.recharge(1.0)
		ProductData.Use.SPILL:
			Spill.make(get_tree().current_scene, player.global_position - player.global_basis.z * 0.7)
	var sound: StringName = &"drink" if data.category == &"drink" else &"eat"
	if data.use == ProductData.Use.BATTERY:
		sound = &"battery"
	elif data.use == ProductData.Use.SPILL:
		sound = &"pour"
	AudioManager.play_at(sound, global_position)
	EventBus.product_used.emit(data)


func _hit(speed: float) -> void:
	if not data.is_fragile or speed < BREAK_SPEED or is_queued_for_deletion():
		return
	AudioManager.play_at(&"glass_break", global_position)
	Spill.make(get_tree().current_scene, global_position)
	EventBus.product_broken.emit(data)
	queue_free()
