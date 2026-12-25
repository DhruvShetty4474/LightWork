class_name Player
extends CharacterBody3D
## First-person clerk: movement, sprint, jump, look, headbob, flashlight and interaction.

@export var speed: float = 3.2
@export var sprint_speed: float = 5.6
@export var sprint_seconds: float = 5.0
@export var recover_seconds: float = 6.0
## After running out, stamina must refill to this share before sprinting again.
@export_range(0.0, 1.0) var exhausted_until: float = 0.4
@export var jump_velocity: float = 3.6
@export var acceleration: float = 12.0
@export var mouse_sensitivity: float = 0.0022
@export var bob_frequency: float = 2.4
@export var bob_amplitude: float = 0.04
## What the security cameras see.
@export var body_look: EntityAppearance

var _bob_time: float = 0.0
var _is_reading: bool = false
var _speed_scale: float = 1.0
var _flashlight_energy: float = 0.0
var _flashlight_failing: bool = false
var _last_step: int = 0
var _prompt: String = ""
var _stamina: float = 1.0
var _exhausted: bool = false
var _last_position: Vector3 = Vector3.ZERO

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D
@onready var flashlight: SpotLight3D = $Head/Camera3D/Flashlight
@onready var ray: RayCast3D = $Head/Camera3D/InteractRay
@onready var footstep: AudioStreamPlayer = $Footstep
@onready var body: EntityVisual = $Body
@onready var _head_height: float = head.position.y


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_flashlight_energy = flashlight.light_energy
	camera.cull_mask &= ~EntityVisual.LAYER_CAMERA_ONLY
	body.build(body_look)
	body.set_visibility(false, true)
	_last_position = global_position
	EventBus.note_opened.connect(func(_note: RuleNoteData) -> void: _is_reading = true)
	EventBus.rule_book_opened.connect(func() -> void: _is_reading = true)
	EventBus.diary_opened.connect(func() -> void: _is_reading = true)
	EventBus.reading_closed.connect(func() -> void: _is_reading = false)
	EventBus.disturbance_changed.connect(_on_disturbance_changed)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not _is_reading:
			_look((event as InputEventMouseMotion).relative)
	elif event is InputEventMouseButton and event.is_pressed():
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("release_mouse"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event.is_action_pressed("interact"):
		_try_interact()
	elif event.is_action_pressed("flashlight"):
		flashlight.visible = not flashlight.visible
	elif event.is_action_pressed("alt_interact"):
		_try_alt_interact()
	elif event.is_action_pressed("diary"):
		(EventBus.reading_closed if _is_reading else EventBus.diary_opened).emit()


# Movement happens in physics steps. The view glides between them, or it would judder.
func _process(delta: float) -> void:
	var behind: Vector3 = _last_position.lerp(global_position, Engine.get_physics_interpolation_fraction())
	# A jump this big was a teleport.
	if behind.distance_squared_to(global_position) > 1.0:
		behind = global_position
	head.global_position = behind + Vector3.UP * _head_height
	_update_headbob(delta)
	body.is_walking = is_moving()
	body.walk_speed = Vector2(velocity.x, velocity.z).length()


func _physics_process(delta: float) -> void:
	_last_position = global_position
	var input: Vector2 = Vector2.ZERO
	if not _is_reading:
		input = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var current_speed: float = _update_sprint(input, delta) * _speed_scale
	var target: Vector3 = global_basis * Vector3(input.x, 0.0, input.y) * current_speed
	velocity.x = move_toward(velocity.x, target.x, acceleration * delta)
	velocity.z = move_toward(velocity.z, target.z, acceleration * delta)
	if not is_on_floor():
		velocity += get_gravity() * delta
	elif Input.is_action_just_pressed("jump") and not _is_reading:
		velocity.y = jump_velocity
	move_and_slide()
	_update_prompt()
	if _flashlight_failing:
		flashlight.light_energy = _flashlight_energy * randf_range(0.0, 0.5)


func is_moving() -> bool:
	return Vector2(velocity.x, velocity.z).length() > 0.3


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


## Drains or refills stamina and returns the speed to move at.
func _update_sprint(input: Vector2, delta: float) -> float:
	var sprinting: bool = Input.is_action_pressed("sprint") and input.y < 0.0 and not _exhausted
	var before: float = _stamina
	if sprinting:
		_stamina = maxf(_stamina - delta / sprint_seconds, 0.0)
		_exhausted = _stamina == 0.0
	else:
		_stamina = minf(_stamina + delta / recover_seconds, 1.0)
		if _stamina >= exhausted_until:
			_exhausted = false
	if _stamina != before:
		EventBus.stamina_changed.emit(_stamina)
	return sprint_speed if sprinting else speed


func _look(relative: Vector2) -> void:
	rotate_y(-relative.x * mouse_sensitivity)
	head.rotation.x = clampf(
		head.rotation.x - relative.y * mouse_sensitivity, deg_to_rad(-85.0), deg_to_rad(85.0)
	)


func _update_headbob(delta: float) -> void:
	var ground_speed: float = Vector2(velocity.x, velocity.z).length()
	var target: Vector3 = Vector3.ZERO
	if is_on_floor() and ground_speed > 0.1:
		_bob_time += delta * ground_speed
		var step: int = int(_bob_time * bob_frequency / TAU)
		if step != _last_step:
			_last_step = step
			footstep.pitch_scale = randf_range(0.85, 1.1)
			footstep.play()
		target.y = sin(_bob_time * bob_frequency) * bob_amplitude
		target.x = cos(_bob_time * bob_frequency * 0.5) * bob_amplitude * 0.5
	camera.position = camera.position.lerp(target, minf(delta * 12.0, 1.0))


func _get_target() -> Interactable:
	var target: Interactable = Interactable.find_on(ray.get_collider())
	return target if target != null and target.can_interact else null


func _try_interact() -> void:
	if _is_reading:
		EventBus.reading_closed.emit()
		return
	if not ShiftManager.is_running:
		EventBus.restart_requested.emit()
		return
	var target: Interactable = _get_target()
	if target != null:
		target.interact(self)


func _try_alt_interact() -> void:
	var target: Interactable = null if _is_reading else _get_target()
	if target != null:
		target.alt_interact(self)


func _update_prompt() -> void:
	var target: Interactable = null if _is_reading else _get_target()
	var text: String = target.get_prompt() if target != null else ""
	if text != _prompt:
		_prompt = text
		EventBus.prompt_changed.emit(text)


func _on_disturbance_changed(kind: StringName, is_active: bool) -> void:
	if kind == &"slow":
		_speed_scale = 0.5 if is_active else 1.0
	elif kind == &"flashlight":
		_flashlight_failing = is_active
		flashlight.light_energy = _flashlight_energy
