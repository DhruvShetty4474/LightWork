class_name Player
extends CharacterBody3D
## First-person clerk: movement, look, headbob and interaction. Hands, Flashlight and Nerves
## are separate child nodes.

@export_group("Movement")
@export var speed: float = 3.2
@export var sprint_speed: float = 5.2
@export var crouch_speed: float = 1.6
@export var acceleration: float = 12.0
@export var jump_velocity: float = 3.6
@export var crouch_height: float = 1.05
@export var stand_height: float = 1.75

@export_group("Stamina")
@export var sprint_seconds: float = 5.0
@export var recover_seconds: float = 6.0
## After running out, stamina must refill to this share before sprinting again.
@export_range(0.0, 1.0) var exhausted_until: float = 0.4
## Share of stamina a sprint costs while something from the energy shelf still works.
@export_range(0.0, 1.0) var boosted_cost: float = 0.35

@export_group("View")
@export var mouse_sensitivity: float = 0.0022
@export var bob_frequency: float = 2.4
@export var bob_amplitude: float = 0.04
## What the security cameras see.
@export var body_look: EntityAppearance

@export_group("Feet")
@export var step_length: float = 0.78

const SLIP_CONTROL: float = 0.2

var _bob_time: float = 0.0
var _is_reading: bool = false
var _speed_scale: float = 1.0
var _walked: float = 0.0
var _prompt: String = ""
var _stamina: float = 1.0
var _exhausted: bool = false
var _boost: float = 0.0
var _is_crouching: bool = false
var _was_on_floor: bool = true
var _fall_speed: float = 0.0
var _last_position: Vector3 = Vector3.ZERO
var _ended_at: int = 0

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D
@onready var flashlight: Flashlight = $Head/Camera3D/Flashlight
@onready var ray: RayCast3D = $Head/Camera3D/InteractRay
@onready var hands: Hands = $Head/Camera3D/Hands
@onready var nerves: Nerves = $Nerves
@onready var body: EntityVisual = $Body
@onready var _shape: CapsuleShape3D = ($CollisionShape3D as CollisionShape3D).shape as CapsuleShape3D
@onready var _collision: CollisionShape3D = $CollisionShape3D
@onready var _eye_drop: float = stand_height - head.position.y
@onready var _head_height: float = head.position.y


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	camera.cull_mask &= ~EntityVisual.LAYER_CAMERA_ONLY
	body.build(body_look)
	body.set_visibility(false, true)
	body.set_casts_shadow(false)
	_last_position = global_position
	Settings.changed.connect(func() -> void: camera.fov = Settings.field_of_view)
	camera.fov = Settings.field_of_view
	EventBus.note_opened.connect(func(_note: RuleNoteData) -> void: _is_reading = true)
	EventBus.rule_book_opened.connect(func() -> void: _is_reading = true)
	EventBus.diary_opened.connect(func() -> void: _is_reading = true)
	EventBus.reading_closed.connect(func() -> void: _is_reading = false)
	EventBus.disturbance_changed.connect(_on_disturbance_changed)
	EventBus.shift_ended.connect(func(_survived: bool) -> void: _ended_at = Time.get_ticks_msec())


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not _is_reading:
			_look((event as InputEventMouseMotion).relative)
	elif event is InputEventMouseButton and event.is_pressed() and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("interact"):
		_try_interact()
	elif event.is_action_pressed("alt_interact"):
		_try_alt_interact()
	elif event.is_action_pressed("diary"):
		if ShiftManager.is_running:
			(EventBus.reading_closed if _is_reading else EventBus.diary_opened).emit()
	elif _is_reading:
		return
	elif event.is_action_pressed("flashlight"):
		flashlight.toggle()
	elif event.is_action_pressed("use_item"):
		hands.use_item()
	elif event.is_action_pressed("throw_item"):
		hands.throw()
	elif event.is_action_pressed("rotate_item"):
		hands.turn_item()


# Movement happens in physics steps. The view glides between them, or it would judder.
func _process(delta: float) -> void:
	var behind: Vector3 = _last_position.lerp(global_position, Engine.get_physics_interpolation_fraction())
	# A jump this big was a teleport.
	if behind.distance_squared_to(global_position) > 1.0:
		behind = global_position
	var height: float = (crouch_height if _is_crouching else stand_height) - _eye_drop
	_head_height = lerpf(_head_height, height, minf(delta * 10.0, 1.0))
	head.global_position = behind + Vector3.UP * _head_height
	_update_headbob(delta)
	body.is_walking = is_moving()
	body.walk_speed = Vector2(velocity.x, velocity.z).length()
	_boost = maxf(_boost - delta, 0.0)


func _physics_process(delta: float) -> void:
	_last_position = global_position
	var input: Vector2 = Vector2.ZERO
	if not _is_reading:
		input = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	_update_crouch()
	var current_speed: float = _update_sprint(input, delta) * _speed_scale * hands.get_speed_scale()
	var target: Vector3 = global_basis * Vector3(input.x, 0.0, input.y) * current_speed
	var grip: float = acceleration * (SLIP_CONTROL if _is_on_spill() else 1.0)
	velocity.x = move_toward(velocity.x, target.x, grip * delta)
	velocity.z = move_toward(velocity.z, target.z, grip * delta)
	if not is_on_floor():
		velocity += get_gravity() * delta
		_fall_speed = -velocity.y
	elif Input.is_action_just_pressed("jump") and not _is_reading and not _is_crouching:
		velocity.y = jump_velocity
	move_and_slide()
	_update_steps(delta)
	var aimed: Interactable = null if _is_reading else _get_target()
	hands.update_spot(aimed)
	if Input.is_action_pressed("interact") and not _is_reading:
		hands.hold_interact(aimed, delta)
	_update_prompt(aimed)


func is_moving() -> bool:
	return Vector2(velocity.x, velocity.z).length() > 0.3


func is_crouching() -> bool:
	return _is_crouching


## True when the entity is in view. min_dot is how central it must be, up to 1.0.
func sees(entity: Entity, min_dot: float) -> bool:
	return entity.visible_to_eye and sees_point(entity.get_eye_point(), min_dot)


func sees_point(point: Vector3, min_dot: float) -> bool:
	if _is_reading:
		return false
	var eye: Vector3 = camera.global_position
	if (-camera.global_basis.z).dot(eye.direction_to(point)) < min_dot:
		return false
	return has_clear_line(eye, point)


func is_shining_on(entity: Entity) -> bool:
	return (
		flashlight.visible
		and entity.global_position.distance_to(global_position) < flashlight.spot_range
		and sees(entity, cos(deg_to_rad(flashlight.spot_angle)))
	)


func has_clear_line(from: Vector3, to: Vector3) -> bool:
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


# What the products do

func eat(amount: float) -> void:
	_stamina = minf(_stamina + amount, 1.0)
	_exhausted = false
	EventBus.stamina_changed.emit(_stamina)


func boost(seconds: float) -> void:
	_boost = seconds
	eat(1.0)
	EventBus.message_shown.emit("You feel awake. Really awake.")


func calm(amount: float) -> void:
	nerves.calm(amount)
	EventBus.message_shown.emit("You breathe out.")


func recharge(amount: float) -> void:
	flashlight.recharge(amount)
	EventBus.message_shown.emit("The flashlight is bright again.")


## Whatever the clerk helps themselves to comes out of their pay.
func charge(product: ProductData, what: String) -> void:
	ShiftManager.add_pay(-product.price)
	EventBus.message_shown.emit("%s: %s.  -$%d from your pay" % [what, product.display_name, product.price])


## Drains or refills stamina and returns the speed to move at.
func _update_sprint(input: Vector2, delta: float) -> float:
	var sprinting: bool = (
		Input.is_action_pressed("sprint") and input.y < 0.0 and not _exhausted and not _is_crouching
	)
	var before: float = _stamina
	if sprinting:
		_stamina = maxf(_stamina - delta / sprint_seconds * (boosted_cost if _boost > 0.0 else 1.0), 0.0)
		_exhausted = _stamina == 0.0
	else:
		_stamina = minf(_stamina + delta / recover_seconds, 1.0)
		if _stamina >= exhausted_until:
			_exhausted = false
	if _stamina != before:
		EventBus.stamina_changed.emit(_stamina)
	if _is_crouching:
		return crouch_speed
	return sprint_speed if sprinting else speed


## Standing up again needs headroom.
func _update_crouch() -> void:
	var wants: bool = Input.is_action_pressed("crouch") and not _is_reading
	if wants == _is_crouching:
		return
	if not wants and test_move(global_transform, Vector3.UP * (stand_height - crouch_height)):
		return
	_is_crouching = wants
	_shape.height = crouch_height if wants else stand_height
	_collision.position.y = _shape.height * 0.5


func _is_on_spill() -> bool:
	for node: Node in get_tree().get_nodes_in_group(Spill.GROUP):
		if (node as Node3D).global_position.distance_squared_to(global_position) < 0.2:
			return true
	return false


func _update_steps(delta: float) -> void:
	if is_on_floor() and not _was_on_floor and _fall_speed > 1.5:
		Footsteps.play(self, global_position, 1.0, 4.0, &"Movement")
	_was_on_floor = is_on_floor()
	var pace: float = Vector2(velocity.x, velocity.z).length()
	if not is_on_floor() or pace < 0.3:
		return
	_walked += pace * delta
	# Longer strides at a run, short careful ones when crouched.
	if _walked >= step_length * lerpf(0.75, 1.45, clampf((pace - 1.0) / 4.0, 0.0, 1.0)):
		_walked = 0.0
		var loudness: float = -16.0 if _is_crouching else lerpf(-8.0, 1.0, clampf((pace - 2.0) / 3.5, 0.0, 1.0))
		Footsteps.play(self, global_position, 1.0, loudness, &"Movement")


func _look(relative: Vector2) -> void:
	var turn: Vector2 = relative * mouse_sensitivity * Settings.sensitivity
	rotate_y(-turn.x)
	head.rotation.x = clampf(head.rotation.x - turn.y, deg_to_rad(-85.0), deg_to_rad(85.0))
	hands.add_sway(relative)


func _update_headbob(delta: float) -> void:
	var ground_speed: float = Vector2(velocity.x, velocity.z).length()
	var target: Vector3 = Vector3.ZERO
	if is_on_floor() and ground_speed > 0.1:
		_bob_time += delta * ground_speed
		target.y = sin(_bob_time * bob_frequency) * bob_amplitude
		target.x = cos(_bob_time * bob_frequency * 0.5) * bob_amplitude * 0.5
	# Frightened hands and head are never quite still.
	target += Vector3(sin(_bob_time * 31.0), sin(Time.get_ticks_msec() * 0.021), 0.0) * 0.003 * nerves.fear
	camera.position = camera.position.lerp(target, minf(delta * 12.0, 1.0))


func _get_target() -> Interactable:
	if not ray.is_colliding():
		return null
	var target: Interactable = Interactable.find_on(ray.get_collider())
	if target == null:
		var shelf: ProductShelf = ProductShelf.find_at(get_tree(), ray.get_collision_point())
		target = shelf.get_interactable() if shelf != null else null
	return target if target != null and target.can_interact else null


func _try_interact() -> void:
	if _is_reading:
		EventBus.reading_closed.emit()
		return
	if not ShiftManager.is_running:
		# So that a key press meant for the last second of the shift doesn't skip the ending.
		if Time.get_ticks_msec() - _ended_at > 1500:
			EventBus.restart_requested.emit()
		return
	var target: Interactable = _get_target()
	if not hands.interact(target) and target != null:
		target.interact(self)


func _try_alt_interact() -> void:
	var target: Interactable = null if _is_reading else _get_target()
	if target != null and not target.alt_prompt_text.is_empty() and target.get_item_prompt(hands.held).is_empty():
		target.alt_interact(self)
	elif not _is_reading:
		hands.drop()


func _update_prompt(target: Interactable) -> void:
	var text: String = "" if _is_reading or not ShiftManager.is_running else hands.describe(target)
	if text != _prompt:
		_prompt = text
		EventBus.prompt_changed.emit(text)


func _on_disturbance_changed(kind: StringName, is_active: bool) -> void:
	if kind == &"slow":
		_speed_scale = 0.5 if is_active else 1.0
