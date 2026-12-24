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

var _bob_time: float = 0.0
var _last_step: int = 0
var _clipboard_open: bool = false
var _reading_note: bool = false
var _prompt: String = ""
var _stamina: float = 1.0
var _exhausted: bool = false

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D
@onready var flashlight: SpotLight3D = $Head/Camera3D/Flashlight
@onready var ray: RayCast3D = $Head/Camera3D/InteractRay
@onready var footstep: AudioStreamPlayer = $Footstep


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.note_opened.connect(_on_note_opened)
	EventBus.note_closed.connect(_on_note_closed)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not _reading_note:
			_look((event as InputEventMouseMotion).relative)
	elif event is InputEventMouseButton and event.is_pressed():
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("release_mouse"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event.is_action_pressed("interact"):
		_try_interact()
	elif event.is_action_pressed("flashlight"):
		flashlight.visible = not flashlight.visible
	elif event.is_action_pressed("clipboard") and not _reading_note:
		_clipboard_open = not _clipboard_open
		EventBus.clipboard_toggled.emit(_clipboard_open)


func _physics_process(delta: float) -> void:
	var input: Vector2 = Vector2.ZERO
	if not _reading_note:
		input = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var current_speed: float = _update_sprint(input, delta)
	var target: Vector3 = global_basis * Vector3(input.x, 0.0, input.y) * current_speed
	velocity.x = move_toward(velocity.x, target.x, acceleration * delta)
	velocity.z = move_toward(velocity.z, target.z, acceleration * delta)
	if not is_on_floor():
		velocity += get_gravity() * delta
	elif Input.is_action_just_pressed("jump") and not _reading_note:
		velocity.y = jump_velocity
	move_and_slide()
	_update_headbob(delta)
	_update_prompt()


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
	if _reading_note:
		EventBus.note_closed.emit()
		return
	var target: Interactable = _get_target()
	if target != null:
		target.interact(self)


func _update_prompt() -> void:
	var target: Interactable = null if _reading_note else _get_target()
	var text: String = "[E] " + target.prompt_text if target != null else ""
	if text != _prompt:
		_prompt = text
		EventBus.prompt_changed.emit(text)


func _on_note_opened(_note: RuleNoteData) -> void:
	_reading_note = true
	if _clipboard_open:
		_clipboard_open = false
		EventBus.clipboard_toggled.emit(false)


func _on_note_closed() -> void:
	_reading_note = false
