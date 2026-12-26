class_name Hands
extends Node3D
## What the player is holding, and everything that can be done with it. The right hand takes things,
## the left one carries the basket.

const GHOST: Material = preload("res://assets/materials/placement_ghost.tres")
const TURN_STEP: float = PI / 4.0
## Where food goes, from the camera.
const MOUTH: Vector3 = Vector3(0.05, -0.17, -0.27)
const REACH_SECONDS: float = 0.42

@export var throw_speed: float = 7.0
## Heavier than this and it can't be thrown far.
@export var light_weight: float = 2.0
## Kilograms the player can lift.
@export var max_weight: float = 32.0
## Speed lost when carrying the most that can be carried.
@export_range(0.0, 1.0) var load_slowdown: float = 0.45

var held: Carryable
var basket: ShoppingBasket

var _spot: Variant = null
var _repeat: float = 0.0
var _sway: Vector2 = Vector2.ZERO
var _use_left: float = 0.0
## The key was pressed to do something with the held thing, and is still down.
var _is_repeating: bool = false
## A thing the empty right hand is putting in the basket.
var _passing: Node3D
var _pass_left: float = 0.0
var _grip: Dictionary[String, float] = {"L": 0.0, "R": 0.0}
var _grip_points: Dictionary[String, Vector3] = {"L": Vector3.ZERO, "R": Vector3.ZERO}
var _basket_anchor: Node3D = Node3D.new()
var _basket_lag: Vector3 = Vector3.ZERO
var _anchor: Node3D = Node3D.new()
var _ghost: MeshInstance3D = MeshInstance3D.new()

@onready var player: Player = owner as Player


func _ready() -> void:
	add_child(_anchor)
	_basket_anchor.top_level = true
	add_child(_basket_anchor)
	_ghost.material_override = GHOST
	_ghost.top_level = true
	_ghost.visible = false
	_ghost.layers = EntityVisual.LAYER_EYE_ONLY
	_ghost.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_ghost)


func _process(delta: float) -> void:
	_sway = _sway.lerp(Vector2.ZERO, minf(delta * 8.0, 1.0))
	if held != null and not is_instance_valid(held):
		held = null
	_carry_basket(delta)
	if held != null:
		_carry_held(delta)
	_move_arms(delta)


func _carry_held(delta: float) -> void:
	var dip: float = sin(_use_left * 9.0) * 0.05 if _use_left > 0.0 else 0.0
	var place_at: Vector3 = held.hold_offset
	var turn: Quaternion = Quaternion(Vector3.UP, deg_to_rad(held.hold_yaw) + held.turn)
	if _use_left > 0.0 and held is Product and (held as Product).is_eaten():
		place_at = MOUTH - Vector3.UP * held.get_size().y * 0.5
		turn = Quaternion(Vector3.RIGHT, 0.5) * turn
	_anchor.position = _anchor.position.lerp(
		place_at + Vector3(_sway.x, _sway.y + dip, dip), 1.0 - exp(-delta * 13.0)
	)
	_anchor.quaternion = _anchor.quaternion.slerp(turn, 1.0 - exp(-delta * 13.0))
	if _use_left > 0.0:
		_use_left -= delta
		if _use_left <= 0.0:
			_finish_use()


## Hangs straight down beside the clerk, whichever way they look.
func _carry_basket(delta: float) -> void:
	if basket == null:
		return
	var facing: Basis = Basis(Vector3.UP, player.global_rotation.y)
	var hang: Transform3D = Transform3D(
		facing * Basis(Vector3.UP, deg_to_rad(basket.hold_yaw)),
		player.head.global_position + facing * (basket.hold_offset + Vector3(_sway.x, _sway.y, 0.0) * 0.5) - Vector3.UP * ShoppingBasket.HANDLE
	)
	var from: Transform3D = _basket_anchor.global_transform
	# Keeps up with walking, and only glides in when it is first picked up.
	_basket_lag = _basket_lag.lerp(Vector3.ZERO, 1.0 - exp(-delta * 10.0))
	_basket_anchor.global_transform = Transform3D(
		Basis(from.basis.get_rotation_quaternion().slerp(hang.basis.get_rotation_quaternion(), 1.0 - exp(-delta * 16.0))),
		hang.origin + _basket_lag
	)


## Tells the body where its hands belong.
func _move_arms(delta: float) -> void:
	var wants: Dictionary[String, bool] = {"L": false, "R": false}
	_pass_left = maxf(_pass_left - delta, 0.0)
	if held != null:
		var grips: Array[Vector3] = held.get_grips()
		wants["R"] = true
		_grip_points["R"] = held.global_transform * grips[0]
		if grips.size() > 1:
			wants["L"] = true
			_grip_points["L"] = held.global_transform * grips[1]
	elif _pass_left > 0.0 and is_instance_valid(_passing):
		wants["R"] = true
		_grip_points["R"] = _passing.global_position + player.global_basis.x * 0.04 + Vector3.UP * 0.05
	if basket != null:
		wants["L"] = true
		_grip_points["L"] = basket.global_transform * basket.get_grips()[0]
	for side: String in _grip:
		_grip[side] = move_toward(_grip[side], 1.0 if wants[side] else 0.0, delta * (9.0 if wants[side] else 4.5))
		for each: ClerkBody in [player.own_body, player.body]:
			each.set_hand(side, _grip_points[side], smoothstep(0.0, 1.0, _grip[side]))


func add_sway(relative: Vector2) -> void:
	_sway = (_sway + Vector2(-relative.x, relative.y) * 0.0004).limit_length(0.06)


## 1.0 with empty hands, less the heavier the load.
func get_speed_scale() -> float:
	var load_weight: float = (held.get_weight() if held != null else 0.0) + (basket.get_weight() if basket != null else 0.0)
	return 1.0 - load_slowdown * clampf(load_weight / max_weight, 0.0, 1.0)


func is_busy() -> bool:
	return _use_left > 0.0


## Products go into the basket when there is one with room, unless is_for_hand.
func take(item: Carryable, is_for_hand: bool = false) -> bool:
	_is_repeating = false
	if item is ShoppingBasket:
		return _take_basket(item as ShoppingBasket)
	if item is StockBox and held == null and (item as StockBox).offer(player):
		return true
	if held != null:
		EventBus.message_shown.emit("Your hands are full.")
		return _refuse(item)
	if basket != null and item.get_grips().size() > 1:
		EventBus.message_shown.emit("That takes both hands. Put the basket down first.")
		return _refuse(item)
	if basket != null and item is Product and not is_for_hand and basket.fits(item as Product):
		_drop_in(basket, item as Product, _where_is(item))
		return true
	if item.get_weight() > max_weight:
		EventBus.message_shown.emit("Too heavy. Take some out first.")
		return _refuse(item)
	var from: Transform3D = _where_is(item)
	held = item
	held.turn = 0.0
	held.hold(_anchor)
	_anchor.position = to_local(from.origin).limit_length(1.2)
	_anchor.quaternion = (global_basis.inverse() * from.basis).get_rotation_quaternion()
	AudioManager.play_at(&"pick_" + item.get_sound(), global_position)
	_announce()
	return true


func _take_basket(item: ShoppingBasket) -> bool:
	if basket != null:
		EventBus.message_shown.emit("One basket is enough.")
		return _refuse(item)
	if held != null and held.get_grips().size() > 1:
		EventBus.message_shown.emit("You need a free hand for that.")
		return _refuse(item)
	var from: Transform3D = _where_is(item)
	basket = item
	_basket_anchor.global_transform = from
	basket.hold(_basket_anchor)
	var facing: Basis = Basis(Vector3.UP, player.global_rotation.y)
	_basket_lag = (from.origin - player.head.global_position - facing * item.hold_offset + Vector3.UP * ShoppingBasket.HANDLE).limit_length(1.5)
	AudioManager.play_at(&"pick_" + item.get_sound(), global_position)
	_announce()
	return true


## Puts the basket on the floor or the counter in front.
func put_down_basket() -> void:
	if basket == null:
		return
	var near: Vector3 = player.global_position - player.global_basis.z * 0.75
	if player.ray.is_colliding() and player.ray.get_collision_normal().y > Placement.FLAT:
		near = player.ray.get_collision_point()
	var yaw: float = player.rotation.y + PI * 0.5
	var spot: Variant = Placement.find_spot(get_world_3d(), basket, near, yaw)
	if spot == null:
		EventBus.message_shown.emit("There's no room for the basket here.")
		return
	var item: ShoppingBasket = basket
	basket = null
	item.release(_world(), spot as Transform3D)
	AudioManager.play_at(&"place_" + item.get_sound(), item.global_position)
	_announce()


func discard_basket() -> void:
	if basket != null:
		basket.queue_free()
		basket = null
		_announce()


## One key both ways: the held product goes into the basket, or the last one in comes out.
func swap_with_basket() -> void:
	if basket == null or is_busy():
		return
	if held == null:
		take_from(basket)
	elif held is Product:
		stow_in(basket)


func stow_in(target: ShoppingBasket) -> void:
	var item: Product = held as Product
	if item == null or is_busy():
		return
	if not target.fits(item):
		EventBus.message_shown.emit("It won't fit in the basket.")
		return
	_let_go()
	_drop_in(target, item, item.global_transform)


func take_from(source: ShoppingBasket) -> void:
	if held != null:
		EventBus.message_shown.emit("Your hands are full.")
	elif source.get_count() > 0:
		take(source.take_out(), true)


func _drop_in(target: ShoppingBasket, item: Product, from: Transform3D) -> void:
	AudioManager.play_at(&"pick_" + item.get_sound(), from.origin)
	target.put(item, from)
	_passing = item
	_pass_left = REACH_SECONDS
	_announce()


func _where_is(item: Carryable) -> Transform3D:
	if item.is_inside_tree():
		return item.global_transform
	return Transform3D(Basis(Vector3.UP, player.global_rotation.y), player.ray.get_collision_point())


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
		put_down_basket()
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
	if held == null or is_busy():
		return
	if held.get_use_prompt().is_empty():
		if held is Product:
			EventBus.message_shown.emit("There's nothing to do with that here.")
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
		_is_repeating = true
		target.use_item(held, player)
		_announce()
		return true
	if target != null and not target.get_parent() is Carryable and not target.get_parent() is ProductShelf \
			and not target.prompt_text.is_empty():
		return false
	if _spot == null:
		EventBus.message_shown.emit(_why_not(target))
	place()
	return true


func _why_not(target: Interactable) -> String:
	if target != null and target.get_parent() is ProductShelf and held is Product:
		var shelf: ProductShelf = target.get_parent() as ProductShelf
		if not (held as Product).is_intact():
			return "Nobody would buy that now."
		if not shelf.fits((held as Product).data):
			return "It doesn't belong on this shelf."
		if shelf.product == (held as Product).data:
			return "This shelf is full."
		return "This shelf is for %s." % shelf.product.display_name
	return "It won't stand there."


func release_key() -> void:
	_is_repeating = false


## Keeps going while the key is held, for restocking and mopping.
func hold_interact(target: Interactable, delta: float) -> void:
	if not _is_repeating or held == null or target == null or target.repeat_seconds <= 0.0:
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
	var with_basket: String = ""
	if basket != null:
		with_basket = "Basket  (%d)" % basket.get_count()
		if held is Product:
			with_basket += "     [%s] Into the basket" % Settings.key_name(&"stow_item")
		elif held == null and basket.get_count() > 0:
			with_basket += "     [%s] Take out %s" % [Settings.key_name(&"stow_item"), basket.peek().get_label()]
	if held == null:
		if basket != null:
			with_basket += "     [%s] Put down" % Settings.key_name(&"alt_interact")
		EventBus.held_changed.emit(with_basket)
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
	EventBus.held_changed.emit("     ".join(parts) + ("" if with_basket.is_empty() else "\n" + with_basket))
