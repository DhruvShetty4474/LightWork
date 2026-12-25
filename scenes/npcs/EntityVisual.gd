class_name EntityVisual
extends Node3D
## Shows an entity's model, plays its movement and lights the room around it. Faces -Z.

const MOTION: AnimationLibrary = preload("res://assets/models/entities/motion.res")
const SOLID_SHADER: Shader = preload("res://assets/shaders/entity_solid.gdshader")
const GHOST_SHADER: Shader = preload("res://assets/shaders/entity_ghost.gdshader")
const LAYER_BOTH: int = 1
const LAYER_CAMERA_ONLY: int = 2
const LAYER_EYE_ONLY: int = 4
const CLOTHES: Array[Color] = [
	Color(0.25, 0.3, 0.42), Color(0.42, 0.2, 0.2), Color(0.25, 0.36, 0.27),
	Color(0.45, 0.4, 0.3), Color(0.2, 0.2, 0.22), Color(0.4, 0.4, 0.45)
]
const TROUSERS: Array[Color] = [Color(0.16, 0.19, 0.28), Color(0.2, 0.18, 0.15), Color(0.12, 0.12, 0.13)]
const SKIN: Array[Color] = [
	Color(0.85, 0.68, 0.56), Color(0.68, 0.5, 0.38), Color(0.45, 0.31, 0.22), Color(0.78, 0.6, 0.45)
]
const HAIR: Array[Color] = [Color(0.08, 0.07, 0.06), Color(0.3, 0.2, 0.12), Color(0.5, 0.48, 0.45)]
const EYE_GLOW: float = 4.0
const ATTACK_LIGHT: Color = Color(1.0, 0.25, 0.15)
const BLEND_SECONDS: float = 0.35
## How far a neck turns, in radians.
const NECK_LIMIT: float = 1.0
const POSES: Array[StringName] = [&"idle", &"idle_drunk", &"idle_lady", &"take", &"zombie", &"scared"]

var is_walking: bool = false
var walk_speed: float = 1.0
var is_talking: bool = false
var is_dangerous: bool = false
## Where the head turns to.
var look_point: Vector3 = Vector3.ZERO
## Name of the chosen model, which decides the voices that suit it.
var body_name: StringName = &""

var _look: EntityAppearance
var _skeleton: Skeleton3D
var _animator: AnimationPlayer
var _materials: Dictionary[StringName, ShaderMaterial] = {}
var _idle: StringName = &""
var _walk: StringName = &""
var _time: float = randf() * 10.0
var _stride: float = 0.0
var _held: float = 0.0
var _hold: float = 0.0
var _gaze: Quaternion = Quaternion.IDENTITY
var _glance: Vector3 = Vector3.ZERO
var _glance_timer: float = 0.0
var _twitch: Vector3 = Vector3.ZERO
var _twitch_timer: float = 1.0
var _reach: float = 0.0
var _lunge: float = 0.0
var _was_walking: bool = false
var _is_attacking: bool = false

@onready var light: OmniLight3D = $Light


func build(appearance: EntityAppearance) -> void:
	_look = appearance
	light.light_color = appearance.light_color
	light.omni_range = appearance.light_range
	light.visible = appearance.light_energy > 0.0
	# From below and in front, like a torch under the chin.
	light.position = Vector3(0.0, appearance.height * 0.5 + 0.1, -1.0)
	if appearance.bodies.is_empty():
		return
	var scene: PackedScene = appearance.bodies.pick_random() as PackedScene
	body_name = StringName(scene.resource_path.get_file().get_basename().trim_suffix("_long"))
	var body: Node3D = scene.instantiate() as Node3D
	add_child(body)
	if appearance.random_clothes:
		body.scale = Vector3.ONE * randf_range(0.95, 1.05)
	for node: Node in body.find_children("*", "MeshInstance3D", true, false):
		var part: MeshInstance3D = node as MeshInstance3D
		part.extra_cull_margin = 1.0
		for surface: int in part.mesh.get_surface_count():
			var slot: StringName = part.mesh.surface_get_material(surface).resource_name
			part.set_surface_override_material(surface, _get_material(slot))
	_skeleton = body.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	_skeleton.motion_scale = _skeleton.get_bone_rest(_bone(&"Hips")).origin.y
	_animator = AnimationPlayer.new()
	_animator.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_skeleton.get_parent().add_child(_animator)
	_animator.add_animation_library(&"", MOTION)
	_idle = appearance.idle_clips.pick_random() as StringName
	_walk = appearance.walk_clips.pick_random() as StringName
	match appearance.motion:
		EntityAppearance.Motion.POSED:
			_strike_pose()
		EntityAppearance.Motion.CAPTURED:
			_animator.play(_idle)
			_animator.advance(randf() * MOTION.get_animation(_idle).length)


func has_body() -> bool:
	return _skeleton != null


func get_face() -> Vector3:
	return _skeleton.global_transform * _skeleton.get_bone_global_pose(_bone(&"Eyes")).origin


func set_lit(is_lit: bool) -> void:
	if _look.eyes_glow_when_lit and _materials.has(&"eye"):
		_materials[&"eye"].set_shader_parameter("glow", EYE_GLOW if is_lit else 0.0)
		# Bright enough to wash out the pupils.
		_materials[&"eye"].set_shader_parameter("static_amount", 0.6 if is_lit else 0.0)


func set_visibility(to_eye: bool, to_camera: bool) -> void:
	var layer: int = LAYER_BOTH
	if not to_eye:
		layer = LAYER_CAMERA_ONLY
	elif not to_camera:
		layer = LAYER_EYE_ONLY
	for node: Node in find_children("*", "VisualInstance3D", true, false):
		(node as VisualInstance3D).layers = layer


## Plays a clip once over everything else. Returns how long it takes.
func perform(clip: StringName) -> float:
	if _animator == null:
		return 0.0
	_animator.play(clip, BLEND_SECONDS)
	_animator.speed_scale = 1.0
	return MOTION.get_animation(clip).length


## Holds a hand out over the counter, then takes it back.
func reach() -> void:
	var tween: Tween = create_tween().set_trans(Tween.TRANS_SINE)
	tween.tween_property(self, "_reach", 1.0, 0.45)
	tween.tween_interval(0.5)
	tween.tween_property(self, "_reach", 0.0, 0.6)


## Throws the upper body forward, as if against a window.
func lunge() -> void:
	_lunge = 1.0
	create_tween().set_ease(Tween.EASE_OUT).tween_property(self, "_lunge", 0.0, 0.5)


## Lit red from below, jaw open, shaking.
func begin_attack() -> void:
	_is_attacking = true
	light.visible = true
	light.light_color = ATTACK_LIGHT
	light.omni_range = 3.0
	light.global_position = get_face() - global_basis.z * 0.35 - Vector3.UP * 0.3


func _process(delta: float) -> void:
	_time += delta
	_update_light()
	if _skeleton == null:
		return
	if _look.motion == EntityAppearance.Motion.POSED and not _is_attacking:
		if _was_walking and not is_walking:
			_strike_pose()
		_was_walking = is_walking
		return
	_held += delta
	if _held < _hold:
		return
	var step: float = _held
	_held = 0.0
	_hold = 0.0
	if _look.jerk_rate > 0.0 and not _is_attacking:
		# Uneven gaps are what make it look wrong rather than merely slow.
		_hold = randf_range(0.4, 2.0) / _look.jerk_rate
	_stride += step * walk_speed * 4.2
	_update_twitch(step)
	match _look.motion:
		EntityAppearance.Motion.CRAWLING:
			_skeleton.reset_bone_poses()
			_crawl()
		EntityAppearance.Motion.FLOATING:
			_skeleton.reset_bone_poses()
			_float()
		_:
			_play_capture(step)
	if _reach > 0.0:
		_bend(&"ArmR", Vector3(1.0 * _reach, 0.0, 0.0))
		_bend(&"ForeR", Vector3(0.35 * _reach, 0.0, 0.0))
	_move_head(step)


func _update_light() -> void:
	if not light.visible:
		return
	var base: float = 3.0 if _is_attacking else _look.light_energy * (1.7 if is_dangerous else 1.0)
	var flicker: float = 0.7 if _is_attacking else minf(_look.light_flicker + (0.25 if is_dangerous else 0.0), 1.0)
	light.light_energy = base * (1.0 - flicker * randf() * absf(sin(_time * 3.1)))


func _play_capture(step: float) -> void:
	var is_performing: bool = (
		_animator.is_playing() and _animator.current_animation != _idle and _animator.current_animation != _walk
	)
	if is_walking and not _look.glides:
		var backwards: bool = _look.walks_backwards
		if _animator.current_animation != _walk:
			_animator.play(_walk, BLEND_SECONDS, -1.0 if backwards else 1.0, backwards)
		# Feet that cover the ground at the speed the body does.
		var natural: float = MOTION.get_animation(_walk).get_meta(&"speed") as float
		_animator.speed_scale = clampf(walk_speed / (natural * _skeleton.motion_scale), 0.4, 2.6)
	elif not is_performing:
		if _animator.current_animation != _idle:
			_animator.play(_idle, BLEND_SECONDS)
		_animator.speed_scale = 1.0
	_animator.advance(step)
	if _is_attacking:
		for side: String in ["L", "R"]:
			_bend("Arm" + side, Vector3(1.5 + randf_range(-0.1, 0.1), 0.0, 0.0))


func _float() -> void:
	_shift(Vector3.UP * (0.02 + sin(_time * 1.1) * 0.02) + Vector3.FORWARD * _lunge * 0.12)
	_bend(&"Hips", Vector3(-0.35 * _lunge, sin(_time * 0.5) * 0.05, sin(_time * 0.7) * 0.05) + _twitch * 0.15)
	for side: float in [-1.0, 1.0]:
		var suffix: String = "L" if side < 0.0 else "R"
		# The hands drag down the glass, then are back at the top.
		var drag: float = fposmod(_time * 0.22 + side * 0.2, 1.0)
		_bend("Arm" + suffix, Vector3(-0.45 * drag * drag, 0.0, 0.0))
		_bend("Fore" + suffix, Vector3(0.25 * drag, 0.0, 0.0))


func _crawl() -> void:
	var pace: float = _stride * 2.4
	var weight: float = 1.0 if is_walking else 0.0
	_shift(Vector3.UP * sin(_time * 5.0) * 0.012)
	_bend(&"Hips", Vector3(0.0, sin(pace) * 0.08 * weight, 0.0) + _twitch * 0.2)
	for pair: int in 3:
		for side: float in [-1.0, 1.0]:
			var suffix: String = "%s%d" % ["L" if side < 0.0 else "R", pair]
			var phase: float = pace + pair * 2.1 + (PI if side > 0.0 else 0.0)
			_bend("Arm" + suffix, Vector3(0.0, sin(phase) * 0.45, side * maxf(cos(phase), 0.0) * 0.35) * weight)
			_bend("Fore" + suffix, Vector3(0.0, 0.0, side * sin(_time * 7.0 + pair) * 0.03))


func _move_head(step: float) -> void:
	var head: Transform3D = _skeleton.get_bone_global_pose(_bone(&"Head"))
	var target: Quaternion = Quaternion.IDENTITY
	var point: Vector3 = look_point
	if _look.random_clothes:
		point = _glance_around(step)
	if point != Vector3.ZERO and (is_dangerous or not _look.ignores_player):
		var forward: Vector3 = head.basis * _skeleton.get_bone_global_rest(_bone(&"Head")).basis.inverse() * Vector3.FORWARD
		var to: Vector3 = (_skeleton.global_transform.affine_inverse() * point - head.origin).normalized()
		if to.z < 0.3 and forward.dot(to) > -0.9:
			target = Quaternion(forward.normalized(), to)
			target = Quaternion.IDENTITY.slerp(target, minf(1.0, NECK_LIMIT / maxf(target.get_angle(), 0.01)))
	_gaze = _gaze.slerp(target, 1.0 - exp(-step * (4.0 if _look.random_clothes else 7.0)))
	_turn(&"Head", _gaze)
	var extra: Vector3 = Vector3(0.0, 0.0, _look.head_tilt) + _twitch * 0.5
	if is_talking and not _has_bone(&"Jaw"):
		extra.x += sin(_time * 7.0) * 0.05 + sin(_time * 11.0) * 0.025
	if _is_attacking:
		extra += Vector3(randf_range(-0.12, 0.12), randf_range(-0.12, 0.12), randf_range(-0.2, 0.2))
	_bend(&"Head", extra)
	if not _has_bone(&"Jaw"):
		return
	var gape: float = 0.05 + 0.04 * sin(_time * 2.0)
	if _is_attacking:
		gape = 0.6
	elif is_talking:
		gape = 0.15 + 0.15 * sin(_time * 17.0)
	elif _look.motion == EntityAppearance.Motion.CRAWLING:
		gape = maxf(sin(_time * 9.0), 0.0) * (0.35 if is_dangerous else 0.12)
	_skeleton.reset_bone_pose(_bone(&"Jaw"))
	_bend(&"Jaw", Vector3(-gape, 0.0, 0.0))


## People meet your eye, then look at something else for a while.
func _glance_around(step: float) -> Vector3:
	_glance_timer -= step
	if _glance_timer <= 0.0:
		_glance_timer = randf_range(1.2, 4.0)
		_glance = Vector3.ZERO
		if randf() < 0.45:
			var aside: Vector3 = Vector3(randf_range(-1.6, 1.6), randf_range(0.7, 2.0), -2.0)
			_glance = global_transform * aside
	return look_point if _glance == Vector3.ZERO or is_talking else _glance


## Every so often something other than a person jerks, for a frame or two.
func _update_twitch(step: float) -> void:
	_twitch = Vector3.ZERO
	if _look.random_clothes:
		return
	_twitch_timer -= step
	if _twitch_timer < 0.0:
		_twitch = Vector3(randf_range(-0.3, 0.3), randf_range(-0.6, 0.6), randf_range(-0.6, 0.6))
	if _twitch_timer < -0.08:
		_twitch_timer = randf_range(0.3, 1.5) if is_dangerous else randf_range(1.5, 6.0)


## Freezes at some moment of a real person's movement.
func _strike_pose() -> void:
	var clip: StringName = POSES.pick_random() as StringName
	_animator.play(clip, 0.0)
	_animator.seek(randf() * MOTION.get_animation(clip).length, true)
	_bend(&"Head", Vector3(randf_range(-0.2, 0.1), randf_range(-0.3, 0.3), randf_range(-0.45, 0.45)))


## Turns a bone around the body's own axes, on top of its current pose. Positive x swings a limb forward.
func _bend(bone: StringName, angles: Vector3) -> void:
	_turn(bone, Quaternion.from_euler(angles))


func _turn(bone: StringName, turn: Quaternion) -> void:
	if not _has_bone(bone):
		return
	var index: int = _bone(bone)
	var parent: int = _skeleton.get_bone_parent(index)
	var above: Quaternion = Quaternion.IDENTITY
	if parent >= 0:
		above = _skeleton.get_bone_global_pose(parent).basis.get_rotation_quaternion()
	_skeleton.set_bone_pose_rotation(
		index, above.inverse() * turn * above * _skeleton.get_bone_pose_rotation(index)
	)


func _shift(offset: Vector3) -> void:
	var hips: int = _bone(&"Hips")
	_skeleton.set_bone_pose_position(hips, _skeleton.get_bone_rest(hips).origin + offset)


func _bone(bone: StringName) -> int:
	return _skeleton.find_bone(bone)


func _has_bone(bone: StringName) -> bool:
	return _bone(bone) >= 0


func _get_material(slot: StringName) -> ShaderMaterial:
	if _materials.has(slot):
		return _materials[slot]
	var material: ShaderMaterial = ShaderMaterial.new()
	material.shader = SOLID_SHADER if _look.alpha >= 1.0 else GHOST_SHADER
	if _look.alpha < 1.0:
		material.set_shader_parameter("alpha", _look.alpha)
	var tint: Color = Color.WHITE
	match slot:
		&"skin":
			tint = SKIN.pick_random() as Color
		&"cloth":
			tint = CLOTHES.pick_random() as Color
		&"trousers":
			tint = TROUSERS.pick_random() as Color
		&"hair":
			tint = HAIR.pick_random() as Color
		&"glow":
			material.set_shader_parameter("glow", EYE_GLOW)
	if slot == &"body":
		material.set_shader_parameter("static_amount", _look.static_amount)
	material.set_shader_parameter("tint", tint)
	_materials[slot] = material
	return material
