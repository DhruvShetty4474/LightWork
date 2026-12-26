class_name Player
extends CharacterBody3D
## First-person clerk: movement, look, headbob and interaction. Hands, Flashlight and Nerves
## are separate child nodes.

@export_group("Movement")
@export var speed: float = 3.2
@export var sprint_speed: float = 5.2
@export var crouch_speed: float = 1.6
## Metres per second gained each second, and lost when stopping or turning back.
@export var acceleration: float = 20.0
@export var braking: float = 28.0
## Steering while off the ground.
@export var air_control: float = 4.0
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
@export var bob_amplitude: float = 0.022
## What the security cameras see.
@export var body_look: EntityAppearance
## What the clerk sees when looking down: the same body without a head.
@export var own_look: EntityAppearance

@export_group("Feet")
@export var step_length: float = 0.78

const SLIP_CONTROL: float = 0.2
## Jumping still works this long after stepping off, or before landing.
const JUMP_GRACE: float = 0.12
const ITEMS_MASK: int = 32
## Loose things heavier than this slow the clerk down when shoved.
const HEAVY: float = 2.5
## The neck is behind the eyes.
const NECK_BACK: float = 0.13
## Things this close to where the clerk looks count as looked at, in metres.
const AIM_SLACK: float = 0.09

## Steps taken; every whole number is a foot landing.
var _steps: float = 0.0
var _landing: float = 0.0
var _since_floor: float = 0.0
var _since_jump: float = 1.0
var _shove: float = 1.0
var _view_height: float = 0.0
var _is_reading: bool = false
var _speed_scale: float = 1.0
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
@onready var body: ClerkBody = $Body
@onready var own_body: ClerkBody = $OwnBody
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
	own_body.build(own_look)
	own_body.set_visibility(true, false)
	own_body.set_casts_shadow(false)
	# Bodies are placed by hand in _process, a little behind the eyes and exactly as tall.
	for each: ClerkBody in [body, own_body]:
		each.scale = Vector3.ONE * head.position.y / each.get_rest_height(&"Eyes")
	_last_position = global_position
	_view_height = global_position.y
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
	elif event.is_action_pressed("stow_item"):
		hands.swap_with_basket()


# Movement happens in physics steps. The view glides between them, or it would judder.
func _process(delta: float) -> void:
	var behind: Vector3 = _last_position.lerp(global_position, Engine.get_physics_interpolation_fraction())
	# A jump this big was a teleport.
	if behind.distance_squared_to(global_position) > 1.0:
		behind = global_position
		_view_height = behind.y
	var height: float = (crouch_height if _is_crouching else stand_height) - _eye_drop
	_head_height = lerpf(_head_height, height, minf(delta * 10.0, 1.0))
	# Kerbs are climbed in an instant. The eyes take a little longer.
	_view_height = lerpf(_view_height, behind.y, 1.0 - exp(-delta * 16.0)) if is_on_floor() else behind.y
	head.global_position = Vector3(behind.x, _view_height + _head_height, behind.z)
	_update_headbob(delta)
	for each: ClerkBody in [body, own_body]:
		each.global_position = Vector3(behind.x, _view_height, behind.z)
		each.crouch = stand_height - _eye_drop - _head_height
	own_body.global_position += global_basis.z * NECK_BACK
	own_body.is_walking = is_moving()
	own_body.walk_speed = Vector2(velocity.x, velocity.z).length()
	body.is_walking = is_moving()
	body.walk_speed = Vector2(velocity.x, velocity.z).length()
	_boost = maxf(_boost - delta, 0.0)


func _physics_process(delta: float) -> void:
	_last_position = global_position
	var input: Vector2 = Vector2.ZERO
	if not _is_reading:
		input = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	_update_crouch()
	var current_speed: float = _update_sprint(input, delta) * _speed_scale * hands.get_speed_scale() * _shove
	var target: Vector3 = global_basis * Vector3(input.x, 0.0, input.y) * current_speed
	_walk_towards(Vector2(target.x, target.z), delta)
	_since_floor = 0.0 if is_on_floor() else _since_floor + delta
	_since_jump = 0.0 if Input.is_action_just_pressed("jump") and not _is_reading else _since_jump + delta
	if not is_on_floor():
		velocity += get_gravity() * delta
		_fall_speed = -velocity.y
	if _since_jump < JUMP_GRACE and _since_floor < JUMP_GRACE and velocity.y <= 0.1 and not _is_crouching:
		velocity.y = jump_velocity
		_since_jump = JUMP_GRACE
		_since_floor = JUMP_GRACE
	move_and_slide()
	_push_items()
	_update_steps(delta)
	var aimed: Interactable = null if _is_reading else _get_target()
	hands.update_spot(aimed)
	if Input.is_action_pressed("interact") and not _is_reading:
		hands.hold_interact(aimed, delta)
	else:
		hands.release_key()
	_update_prompt(aimed)


## Speeds up and stops as one movement, so that a change of direction doesn't drift sideways.
func _walk_towards(target: Vector2, delta: float) -> void:
	var now: Vector2 = Vector2(velocity.x, velocity.z)
	var rate: float = air_control
	if is_on_floor():
		rate = braking if target.dot(now) <= 0.0 or target.length() < now.length() - 0.1 else acceleration
		if _is_on_spill():
			rate = acceleration * 0.6 * SLIP_CONTROL
	elif target == Vector2.ZERO:
		rate = 0.0
	now = now.move_toward(target, rate * delta)
	velocity.x = now.x
	velocity.z = now.y


## Loose goods and cartons underfoot are kicked aside, instead of being walked through.
func _push_items() -> void:
	_shove = 1.0
	var pace: Vector3 = Vector3(velocity.x, 0.0, velocity.z)
	if pace.length() < 0.2:
		return
	var query: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
	query.shape = _shape
	query.transform = _collision.global_transform
	query.collision_mask = ITEMS_MASK
	for hit: Dictionary in get_world_3d().direct_space_state.intersect_shape(query, 8):
		var item: Carryable = hit["collider"] as Carryable
		if item == null or item.is_held or item.freeze:
			continue
		var away: Vector3 = item.global_position - global_position
		away.y = 0.0
		var push: Vector3 = (away.normalized() + pace.normalized()).normalized() * pace.length() * 1.15
		item.linear_velocity = Vector3(push.x, item.linear_velocity.y, push.z)
		if item.get_weight() > HEAVY:
			_shove = 0.55


## What the clerk could use right now, or null.
func get_aimed() -> Interactable:
	return null if _is_reading else _get_target()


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
		and is_moving()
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
		_landing = clampf(_fall_speed * 0.018, 0.0, 0.12)
	_was_on_floor = is_on_floor()
	var pace: float = Vector2(velocity.x, velocity.z).length()
	if not is_on_floor() or pace < 0.3:
		return
	var before: int = floori(_steps)
	# Longer strides at a run, short careful ones when crouched.
	_steps += pace * delta / (step_length * lerpf(0.75, 1.45, clampf((pace - 1.0) / 4.0, 0.0, 1.0)))
	if floori(_steps) > before:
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
		# Lowest as each foot lands, leaning over the one that carries the weight.
		var swing: float = bob_amplitude * clampf(ground_speed / speed, 0.4, 1.4)
		target.y = -cos(_steps * TAU) * swing
		target.x = sin(_steps * PI) * swing * 0.6
	target.y -= _landing
	_landing = move_toward(_landing, 0.0, delta * 0.5)
	# Frightened hands and head are never quite still.
	target += Vector3(sin(Time.get_ticks_msec() * 0.031), sin(Time.get_ticks_msec() * 0.021), 0.0) * 0.003 * nerves.fear
	camera.position = camera.position.lerp(target, minf(delta * 12.0, 1.0))


func _get_target() -> Interactable:
	var target: Interactable = Interactable.find_on(ray.get_collider()) if ray.is_colliding() else null
	if target == null and ray.is_colliding():
		var shelf: ProductShelf = ProductShelf.find_at(get_tree(), ray.get_collision_point())
		target = shelf.get_interactable() if shelf != null else null
	if target != null and target.can_interact:
		return target
	return _find_near_aim()


## Small things lying about needn't be hit exactly.
func _find_near_aim() -> Interactable:
	var eye: Vector3 = camera.global_position
	var ahead: Vector3 = -camera.global_basis.z
	var best: Interactable = null
	var closest: float = AIM_SLACK
	for node: Node in get_tree().get_nodes_in_group(Carryable.GROUP):
		var item: Carryable = node as Carryable
		if item.is_held or not item.interactable.can_interact:
			continue
		var middle: Vector3 = item.global_transform * (Vector3.UP * item.get_size().y * 0.5)
		var along: float = (middle - eye).dot(ahead)
		if along < 0.1 or along > -ray.target_position.z:
			continue
		var miss: float = middle.distance_to(eye + ahead * along)
		if miss < closest and has_clear_line(eye, middle):
			closest = miss
			best = item.interactable
	return best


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
