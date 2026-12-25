class_name Hands
extends Node3D
## What the player is holding, and everything that can be done with it.

const GHOST: Material = preload("res://assets/materials/placement_ghost.tres")
const TURN_STEP: float = PI / 4.0

@export var throw_speed: float = 7.0
## Heavier than this and it can't be thrown far.
@export var light_weight: float = 2.0
## Kilograms the player can lift.
@export var max_weight: float = 32.0
## Speed lost when carrying the most that can be carried.
@export_range(0.0, 1.0) var load_slowdown: float = 0.45

var held: Carryable

var _spot: Variant = null
var _repeat: float = 0.0
var _sway: Vector2 = Vector2.ZERO
var _use_left: float = 0.0
var _anchor: Node3D = Node3D.new()
var _ghost: MeshInstance3D = MeshInstance3D.new()

@onready var player: Player = owner as Player


func _ready() -> void:
	add_child(_anchor)
	_ghost.material_override = GHOST
	_ghost.top_level = true
	_ghost.visible = false
	_ghost.layers = EntityVisual.LAYER_EYE_ONLY
	_ghost.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_ghost)


func _process(delta: float) -> void:
	_sway = _sway.lerp(Vector2.ZERO, minf(delta * 8.0, 1.0))
	if held == null:
		return
	if not is_instance_valid(held):
		held = null
		return
	var dip: float = sin(_use_left * 9.0) * 0.05 if _use_left > 0.0 else 0.0
	_anchor.position = _anchor.position.lerp(
		held.hold_offset + Vector3(_sway.x, _sway.y + dip, dip), minf(delta * 14.0, 1.0)
	)
	_anchor.rotation.y = lerp_angle(_anchor.rotation.y, deg_to_rad(held.hold_yaw) + held.turn, minf(delta * 12.0, 1.0))
	if _use_left > 0.0:
		_use_left -= delta
		if _use_left <= 0.0:
			_finish_use()


func add_sway(relative: Vector2) -> void:
	_sway = (_sway + Vector2(-relative.x, relative.y) * 0.0004).limit_length(0.06)


## 1.0 with empty hands, less the heavier the load.
func get_speed_scale() -> float:
	return 1.0 if held == null else 1.0 - load_slowdown * clampf(held.get_weight() / max_weight, 0.0, 1.0)


func is_busy() -> bool:
	return _use_left > 0.0


func take(item: Carryable) -> bool:
	if item is StockBox and held == null and (item as StockBox).offer(player):
		return true
	if held != null:
		EventBus.message_shown.emit("Your hands are full.")
		return _refuse(item)
	if item.get_weight() > max_weight:
		EventBus.message_shown.emit("Too heavy. Take some out first.")
		return _refuse(item)
	var from: Vector3 = item.global_position if item.is_inside_tree() else player.ray.get_collision_point()
	held = item
	held.turn = 0.0
	held.hold(_anchor)
	_anchor.position = to_local(from).limit_length(1.2)
	AudioManager.play_at(&"pick_" + item.get_sound(), global_position)
	_announce()
	return true


## The held thing is used up or handed over, and no longer exists.
func discard() -> void:
	if held != null:
		held.queue_free()
		_let_go()


## Used up. What's left of it was never paid for.
func finish_item() -> void:
	if held is Product:
		player.charge((held as Product).data, "Used")
	discard()


func drop() -> void:
	if held == null:
		return
	var item: Carryable = held
	var ahead: Vector3 = -player.camera.global_basis.z
	var start: Vector3 = _clear_start(ahead, 0.75)
	_let_go()
	item.release(_world(), Transform3D(Basis(Vector3.UP, player.rotation.y + item.turn), start), player.velocity * 0.5)


func throw() -> void:
	if held == null or is_busy():
		return
	var item: Carryable = held
	var ahead: Vector3 = -player.camera.global_basis.z
	var strength: float = throw_speed * minf(light_weight / maxf(item.get_weight(), light_weight), 1.0)
	var start: Vector3 = _clear_start(ahead, 0.55)
	_let_go()
	item.release(
		_world(), Transform3D(Basis(Vector3.UP, player.rotation.y), start),
		ahead * strength + Vector3.UP * 1.2 + player.velocity
	)
	AudioManager.play_at(&"throw", player.camera.global_position)


func turn_item() -> void:
	if held != null:
		held.turn = wrapf(held.turn + TURN_STEP, -PI, PI)


func use_item() -> void:
	if held == null or is_busy() or held.get_use_prompt().is_empty():
		return
	if held is Product:
		_use_left = (held as Product).data.use_seconds
	else:
		held.use(player)
		_announce()


## Returns true when the key was spent on the thing in hand.
func interact(target: Interactable) -> bool:
	if held == null:
		return false
	if target != null and not target.get_item_prompt(held).is_empty():
		_repeat = maxf(target.repeat_seconds, 0.2)
		target.use_item(held, player)
		_announce()
		return true
	if target != null and not target.get_parent() is Carryable and not target.get_parent() is ProductShelf \
			and not target.prompt_text.is_empty():
		return false
	place()
	return true


## Keeps going while the key is held, for restocking and mopping.
func hold_interact(target: Interactable, delta: float) -> void:
	if held == null or target == null or target.repeat_seconds <= 0.0:
		return
	_repeat -= delta
	if _repeat <= 0.0 and not target.get_item_prompt(held).is_empty():
		_repeat = target.repeat_seconds
		target.use_item(held, player)
		_announce()


func place() -> void:
	if held == null or _spot == null:
		return
	var item: Carryable = held
	var spot: Transform3D = _spot as Transform3D
	_let_go()
	item.release(_world(), spot)
	AudioManager.play_at(&"place_" + item.get_sound(), item.global_position)


## Looks for somewhere to stand the held item near where the player is looking.
func update_spot(target: Interactable) -> void:
	_spot = null
	if held != null and (target == null or target.get_item_prompt(held).is_empty()):
		var ray: RayCast3D = player.ray
		if ray.is_colliding() and ray.get_collision_normal().y > Placement.FLAT:
			var yaw: float = snappedf(player.rotation.y, PI / 2.0) + held.turn
			_spot = Placement.find_spot(get_world_3d(), held, ray.get_collision_point(), yaw)
	_ghost.visible = _spot != null
	if _spot != null:
		_ghost.mesh = _ghost_mesh()
		_ghost.global_transform = _spot as Transform3D
		if _ghost.mesh is BoxMesh:
			_ghost.global_position.y += held.get_size().y * 0.5


func describe(target: Interactable) -> String:
	if held == null:
		return target.get_prompt() if target != null else ""
	var key: String = Settings.key_name(&"interact")
	if target != null:
		var action: String = target.get_item_prompt(held)
		if not action.is_empty():
			return "[%s%s] %s" % ["Hold " if target.repeat_seconds > 0.0 else "", key, action]
		var parent: Node = target.get_parent()
		if parent is ProductShelf:
			var shelf: ProductShelf = parent as ProductShelf
			if held is StockBox and not shelf.fits((held as StockBox).product):
				return "%s doesn't belong here" % (held as StockBox).product.display_name
		elif not parent is Carryable and not target.prompt_text.is_empty():
			return target.get_prompt()
	return "[%s] Place here" % key if _spot != null else ""


func _refuse(item: Carryable) -> bool:
	# Straight off a shelf, so it has nowhere else to be.
	if not item.is_inside_tree():
		item.release(_world(), Transform3D(Basis.IDENTITY, _clear_start(-player.camera.global_basis.z, 0.5)))
	return false


func _finish_use() -> void:
	held.use(player)
	if held is Product and (held as Product).uses_left <= 0:
		finish_item()
	else:
		_announce()


func _let_go() -> void:
	held = null
	_spot = null
	_use_left = 0.0
	_ghost.visible = false
	_announce()


## Never lets go of something on the far side of a wall.
func _clear_start(ahead: Vector3, reach: float) -> Vector3:
	var eye: Vector3 = player.camera.global_position
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(eye, eye + ahead * (reach + 0.25), 9)
	var hit: Dictionary = get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		reach = maxf(eye.distance_to(hit["position"] as Vector3) - 0.25, 0.05)
	return eye + ahead * reach - Vector3.UP * 0.1


func _world() -> Node:
	return get_tree().current_scene


func _ghost_mesh() -> Mesh:
	if held is Product:
		return (held as Product).data.mesh
	var box: BoxMesh = _ghost.mesh as BoxMesh
	if box == null:
		box = BoxMesh.new()
	box.size = held.get_size()
	return box


func _announce() -> void:
	if held == null:
		EventBus.held_changed.emit("")
		return
	var parts: PackedStringArray = [held.get_label()]
	if held is StockBox:
		parts[0] += "  (%d left)" % (held as StockBox).quantity
	elif held is Product and (held as Product).data.uses > 1:
		parts[0] += "  (%d uses)" % (held as Product).uses_left
	if not held.get_use_prompt().is_empty():
		parts.append("[%s] %s" % [Settings.key_name(&"use_item"), held.get_use_prompt()])
	parts.append("[%s] Throw" % Settings.key_name(&"throw_item"))
	parts.append("[%s] Turn" % Settings.key_name(&"rotate_item"))
	parts.append("[%s] Drop" % Settings.key_name(&"alt_interact"))
	EventBus.held_changed.emit("     ".join(parts))
