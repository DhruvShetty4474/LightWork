class_name Spill
extends StaticBody3D
## A puddle. Slippery, noisy underfoot, and it stays until somebody cleans it up.

const SCENE: PackedScene = preload("res://scenes/items/Spill.tscn")
const GROUP: StringName = &"spills"
const CLEAN_PAY: int = 3
const MOP_STROKE: float = 0.2
const CLOTH_STROKE: float = 0.1
const MAX_SPILLS: int = 8

var amount: float = 1.0
var age: float = 0.0

@onready var interactable: Interactable = $Interactable
@onready var puddle: MeshInstance3D = $Puddle


static func make(world: Node, near: Vector3) -> void:
	var space: PhysicsDirectSpaceState3D = (world as Node3D).get_world_3d().direct_space_state
	var hit: Dictionary = space.intersect_ray(
		PhysicsRayQueryParameters3D.create(near + Vector3.UP * 0.3, near + Vector3.DOWN * 3.0, 1)
	)
	if hit.is_empty() or world.get_tree().get_nodes_in_group(GROUP).size() >= MAX_SPILLS:
		return
	var spill: Spill = SCENE.instantiate() as Spill
	# Called from inside a collision, when bodies can't be added.
	world.add_child.call_deferred(spill)
	spill.set_deferred("global_position", (hit["position"] as Vector3) + Vector3.UP * 0.008)
	EventBus.spill_made.emit()


func _ready() -> void:
	puddle.rotation.y = randf() * TAU
	puddle.scale = Vector3.ONE * randf_range(0.8, 1.25)
	interactable.item_prompt = _describe_item
	interactable.item_used.connect(_on_item_used)


func _process(delta: float) -> void:
	age += delta


func clean(share: float) -> void:
	amount -= share
	puddle.transparency = clampf(1.0 - amount, 0.0, 1.0)
	AudioManager.play_at(&"mop", global_position)
	if amount <= 0.01:
		EventBus.chore_completed.emit(&"spill", CLEAN_PAY)
		EventBus.message_shown.emit("Clean enough.  +$%d" % CLEAN_PAY)
		queue_free()


func _describe_item(item: Carryable) -> String:
	if item is Mop:
		return "Mop it up"
	var cloth: Product = item as Product
	if cloth != null and cloth.data.use == ProductData.Use.CLEAN and cloth.uses_left > 0:
		return "Wipe it up"
	return ""


func _on_item_used(item: Carryable, player: Node3D) -> void:
	if item is Mop:
		clean(MOP_STROKE)
		return
	clean(CLOTH_STROKE)
	if randf() < 0.3:
		(item as Product).uses_left -= 1
		if (item as Product).uses_left <= 0:
			(player as Player).hands.finish_item()
