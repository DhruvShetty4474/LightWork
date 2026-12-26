class_name Carryable
extends RigidBody3D
## Anything the player can pick up, carry, put down, drop or throw. Falls and settles by physics.

const GROUP: StringName = &"loose_items"
const LAYER_ITEMS: int = 32
const LOOSE_LAYERS: int = 36  # Interactable + Items
const LOOSE_MASK: int = 41  # World + Barrier + Items
## Softer landings than this make no sound.
const QUIET_SPEED: float = 0.6
const SOUND_GAP_MSEC: int = 120
const LOST_BELOW: float = -2.0

## Where it sits in the player's hands, relative to the camera.
@export var hold_offset: Vector3 = Vector3(0.26, -0.24, -0.5)
@export var hold_yaw: float = -20.0

var is_held: bool = false
## Turned by the player before putting it down.
var turn: float = 0.0

var _last_velocity: Vector3 = Vector3.ZERO
var _last_sound: int = 0
var _safe_spot: Vector3 = Vector3.ZERO

@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	collision_layer = LOOSE_LAYERS
	collision_mask = LOOSE_MASK
	add_to_group(GROUP)
	# Round things roll a little way and stop.
	linear_damp = 0.35
	angular_damp = 1.6
	contact_monitor = true
	max_contacts_reported = 2
	body_entered.connect(_on_body_entered)
	interactable.prompt_text = "Pick up " + get_label()
	interactable.interacted.connect(_on_interacted)
	_safe_spot = global_position


func _physics_process(_delta: float) -> void:
	if is_held or sleeping:
		return
	_last_velocity = linear_velocity
	if global_position.y < LOST_BELOW:
		# Physics lost it through the floor. Put it back where it last rested.
		linear_velocity = Vector3.ZERO
		global_position = _safe_spot + Vector3.UP * 0.1


func _on_interacted(player: Node3D) -> void:
	(player as Player).hands.take(self)


func get_label() -> String:
	return "item"


func get_weight() -> float:
	return mass


## Shape and size used to find room for it.
func get_shape() -> Shape3D:
	return ($CollisionShape3D as CollisionShape3D).shape


func get_size() -> Vector3:
	return Vector3.ONE * 0.1


## Where hands go, from its base: the right one first, then the left if it takes two.
func get_grips() -> Array[Vector3]:
	return [Vector3(get_size().x * 0.5 + 0.012, get_size().y * 0.5, 0.0)]


## What the use button does, or "" for nothing.
func get_use_prompt() -> String:
	return ""


func use(_player: Player) -> void:
	pass


func get_sound() -> StringName:
	return &"box"


## Goes into someone's hand and stops being part of the world.
func hold(hand: Node3D) -> void:
	is_held = true
	freeze = true
	if is_inside_tree():
		reparent(hand, false)
	else:
		hand.add_child(self)
	# Entering the tree for the first time makes it solid, so this comes after.
	collision_layer = 0
	collision_mask = 0
	interactable.can_interact = false
	position = Vector3.ZERO
	rotation = Vector3.ZERO


## Back into the world, standing where it is put or flying off.
func release(world: Node, spot: Transform3D, velocity: Vector3 = Vector3.ZERO) -> void:
	is_held = false
	if is_inside_tree():
		reparent(world, false)
	else:
		world.add_child(self)
	global_transform = spot
	_safe_spot = spot.origin
	collision_layer = LOOSE_LAYERS
	collision_mask = LOOSE_MASK
	interactable.can_interact = true
	freeze = false
	sleeping = false
	continuous_cd = velocity.length() > 2.0
	linear_velocity = velocity
	angular_velocity = Vector3.ZERO
	if velocity.length() > 2.0:
		angular_velocity = Vector3(randf_range(-4, 4), randf_range(-4, 4), randf_range(-4, 4))
	_last_velocity = velocity


## Lands on something. Override to break.
func _hit(_speed: float) -> void:
	pass


func _on_body_entered(_body: Node) -> void:
	var speed: float = _last_velocity.length()
	if is_held or speed < QUIET_SPEED:
		return
	var now: int = Time.get_ticks_msec()
	if now - _last_sound > SOUND_GAP_MSEC:
		_last_sound = now
		AudioManager.play_at(
			&"drop_" + get_sound(), global_position, linear_to_db(clampf(speed / 4.0, 0.15, 1.2))
		)
	_hit(speed)
