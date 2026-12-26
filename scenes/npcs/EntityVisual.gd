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
	Color(0.14, 0.33, 0.35), Color(0.2, 0.2, 0.22), Color(0.4, 0.4, 0.45)
]
const TROUSERS: Array[Color] = [Color(0.16, 0.19, 0.28), Color(0.2, 0.18, 0.15), Color(0.12, 0.12, 0.13)]
const SKIN: Array[Color] = [
	Color(0.85, 0.68, 0.56), Color(0.68, 0.5, 0.38), Color(0.45, 0.31, 0.22), Color(0.78, 0.6, 0.45)
]
const HAIR: Array[Color] = [Color(0.08, 0.07, 0.06), Color(0.3, 0.2, 0.12), Color(0.5, 0.48, 0.45)]
const EYE_GLOW: float = 4.0
## Where a ghost's body starts to break up on its way to the floor, in metres.
const FADE_HEIGHT: float = 0.45
## How far eyes turn in their sockets, in radians, sideways and up or down.
const EYE_LIMIT: Vector2 = Vector2(0.42, 0.24)
const BLINK_SECONDS: float = 0.16
## How far loose hair can trail behind, in metres.
const HAIR_REACH: float = 0.14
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
var _layer: int = LAYER_BOTH
var _is_attacking: bool = false
var _necks: int = 0
## -1 for a head that hangs upside down.
var _jaw_way: float = 1.0
## How closely the extra heads are watching you, 0 to 1.
var _attention: float = 0.0
## Materials painted in tools/bodies, one for each surface.
var _skins: Array[ShaderMaterial] = []
var _faces: Array[MeshInstance3D] = []
var _blink: float = 0.0
var _blink_timer: float = randf_range(0.5, 4.0)
var _eye_aim: Vector2 = Vector2.ZERO
var _eye_drift: Vector2 = Vector2.ZERO
var _eye_timer: float = 0.0
var _mouth: float = 0.0
var _strands: ShaderMaterial
var _hair_at: Vector3 = Vector3.ZERO
var _hair_speed: Vector3 = Vector3.ZERO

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
		body.scale = Vector3.ONE * randf_range(0.97, 1.03)
	var choices: Dictionary[StringName, Color] = {}
	for node: Node in body.find_children("*", "MeshInstance3D", true, false):
		var part: MeshInstance3D = node as MeshInstance3D
		part.extra_cull_margin = 1.0
		for surface: int in part.mesh.get_surface_count():
			var source: Material = part.mesh.surface_get_material(surface)
			if source is ShaderMaterial:
				part.set_surface_override_material(surface, _dress(source as ShaderMaterial, choices))
			else:
				part.set_surface_override_material(surface, _get_material(source.resource_name))
		if part.find_blend_shape_by_name(&"Blink") >= 0:
			_faces.append(part)
	_skeleton = body.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	_skeleton.motion_scale = _skeleton.get_bone_rest(_bone(&"Hips")).origin.y
	if _has_bone(&"Jaw") and _skeleton.get_bone_global_rest(_bone(&"Jaw")).origin.y > get_rest_height(&"Eyes"):
		_jaw_way = -1.0
	while _has_bone(StringName("Neck%d" % _necks)):
		_necks += 1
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


func get_rest_height(bone: StringName) -> float:
	return _skeleton.get_bone_global_rest(_bone(bone)).origin.y


func has_body() -> bool:
	return _skeleton != null


func get_face() -> Vector3:
	return _skeleton.global_transform * _skeleton.get_bone_global_pose(_bone(&"Eyes")).origin


func set_lit(is_lit: bool) -> void:
	if _look.eyes_glow_when_lit:
		for skin: ShaderMaterial in _skins:
			skin.set_shader_parameter("glow", EYE_GLOW if is_lit else 0.0)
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
	_layer = layer
	match_layers(self)


## A body only the cameras see needn't cost a shadow every frame.
func set_casts_shadow(casts: bool) -> void:
	for node: Node in find_children("*", "GeometryInstance3D", true, false):
		(node as GeometryInstance3D).cast_shadow = (
			GeometryInstance3D.SHADOW_CASTING_SETTING_ON if casts else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		)


## Shows something to the same eyes and cameras as the entity itself.
func match_layers(part: Node) -> void:
	for node: Node in part.find_children("*", "VisualInstance3D", true, false):
		(node as VisualInstance3D).layers = _layer


## A point that follows a bone, for things to be held at. Null when there is no such bone.
func attach(bone: StringName) -> BoneAttachment3D:
	if _skeleton == null or not _has_bone(bone):
		return null
	var point: BoneAttachment3D = BoneAttachment3D.new()
	point.bone_name = String(bone)
	_skeleton.add_child(point)
	return point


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
	_move_face(step)
	_move_necks(step)
	_swing_hair(step)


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
	var target: Quaternion = Quaternion.IDENTITY
	var point: Vector3 = look_point
	if _look.random_clothes:
		point = _glance_around(step)
	if point != Vector3.ZERO and (is_dangerous or not _look.ignores_player):
		target = _turn_towards(&"Head", point)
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
	if _look.random_clothes:
		# People keep their mouths shut until they speak, a syllable at a time.
		var syllable: float = maxf(sin(_time * 19.0) * 0.6 + sin(_time * 7.3) * 0.6, 0.0) if is_talking else 0.0
		_mouth = lerpf(_mouth, syllable * 0.12, minf(step * 22.0, 1.0))
		gape = _mouth
	if _is_attacking:
		gape = 0.6
	elif is_talking and not _look.random_clothes:
		gape = 0.15 + 0.15 * sin(_time * 17.0)
	elif _look.motion == EntityAppearance.Motion.CRAWLING:
		gape = maxf(sin(_time * 9.0), 0.0) * (0.35 if is_dangerous else 0.12)
	_skeleton.reset_bone_pose(_bone(&"Jaw"))
	_bend(&"Jaw", Vector3(-gape * _jaw_way, 0.0, 0.0))


## Eyes get there before the head does, never rest on one spot, and blink.
func _move_face(step: float) -> void:
	_blink_timer -= step
	if _blink_timer <= 0.0:
		_blink_timer = randf_range(1.8, 6.0) if randf() > 0.15 else 0.3
		_blink = BLINK_SECONDS
	_blink = maxf(_blink - step, 0.0)
	var closed: float = sin(_blink / BLINK_SECONDS * PI)
	for face: MeshInstance3D in _faces:
		face.set_blend_shape_value(face.find_blend_shape_by_name(&"Blink"), closed)
	if not _has_bone(&"EyeL"):
		return
	_eye_timer -= step
	if _eye_timer <= 0.0:
		_eye_timer = randf_range(0.25, 1.6)
		_eye_drift = Vector2(randf_range(-0.07, 0.07), randf_range(-0.04, 0.03))
	var aim: Vector2 = Vector2.ZERO
	var point: Vector3 = _glance if _glance != Vector3.ZERO and not is_talking else look_point
	if point != Vector3.ZERO and (is_dangerous or not _look.ignores_player):
		var head: Transform3D = _skeleton.global_transform * _skeleton.get_bone_global_pose(_bone(&"Head"))
		var eyes: Vector3 = _skeleton.global_transform * _skeleton.get_bone_global_pose(_bone(&"Eyes")).origin
		var to: Vector3 = (head.basis.inverse() * (point - eyes)).normalized()
		# Bones keep Blender's axes: y is ahead and z is up.
		aim = Vector2(atan2(-to.x, to.y), asin(clampf(to.z, -1.0, 1.0)))
	aim = (aim + _eye_drift).clamp(-EYE_LIMIT, EYE_LIMIT)
	_eye_aim = _eye_aim.lerp(aim, minf(step * 28.0, 1.0))
	var turn: Quaternion = Quaternion(Vector3.BACK, _eye_aim.x) * Quaternion(Vector3.RIGHT, _eye_aim.y)
	for bone: StringName in [&"EyeL", &"EyeR"]:
		_skeleton.set_bone_pose_rotation(_bone(bone), turn)


## Long hair sets off after the head does, and goes on a little when it stops.
func _swing_hair(step: float) -> void:
	if _strands == null:
		return
	var head: Vector3 = get_face()
	if head.distance_squared_to(_hair_at) > 1.0:
		_hair_at = head
		_hair_speed = Vector3.ZERO
	var part: float = minf(step, 0.03)
	_hair_speed += ((head - _hair_at) * 70.0 - _hair_speed * 7.0) * part
	_hair_at += _hair_speed * part
	_strands.set_shader_parameter("drift", (_hair_at - head).limit_length(HAIR_REACH))


## How far a bone has to turn to face a point, within what a neck allows.
func _turn_towards(bone: StringName, point: Vector3) -> Quaternion:
	var pose: Transform3D = _skeleton.get_bone_global_pose(_bone(bone))
	var forward: Vector3 = pose.basis * _skeleton.get_bone_global_rest(_bone(bone)).basis.inverse() * Vector3.FORWARD
	var to: Vector3 = (_skeleton.global_transform.affine_inverse() * point - pose.origin).normalized()
	if to.z >= 0.3 or forward.dot(to) <= -0.9:
		return Quaternion.IDENTITY
	var turn: Quaternion = Quaternion(forward.normalized(), to)
	return Quaternion.IDENTITY.slerp(turn, minf(1.0, NECK_LIMIT / maxf(turn.get_angle(), 0.01)))


## Extra heads drift about like eels in a current, until they have all seen you.
func _move_necks(step: float) -> void:
	_attention = move_toward(_attention, 1.0 if is_dangerous or _is_attacking else 0.0, step)
	for index: int in _necks:
		var time: float = _time * (0.8 + index * 0.13) + index * 2.3
		var neck: StringName = StringName("Neck%d" % index)
		var face: StringName = StringName("Face%d" % index)
		_skeleton.reset_bone_pose(_bone(neck))
		_skeleton.reset_bone_pose(_bone(face))
		_bend(neck, Vector3(sin(time) * 0.16, sin(time * 0.7) * 0.22, sin(time * 0.9) * 0.1))
		var point: Vector3 = global_transform * Vector3(sin(time * 0.6 + 2.0) * 1.8, 1.4 + sin(time * 1.2) * 0.5, -3.0)
		if look_point != Vector3.ZERO:
			point = point.lerp(look_point, _attention)
		_turn(face, _turn_towards(face, point))
		if _is_attacking:
			_bend(face, Vector3(randf_range(-0.15, 0.15), randf_range(-0.15, 0.15), 0.0))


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


## A copy of a painted material in this body's own colours. Hair and scalp get the same one.
func _dress(source: ShaderMaterial, choices: Dictionary[StringName, Color]) -> ShaderMaterial:
	var skin: ShaderMaterial = source.duplicate() as ShaderMaterial
	for slot: StringName in [&"top", &"bottom", &"hair"]:
		var list: StringName = StringName("%s_choices" % slot)
		if source.has_meta(list) and not choices.has(slot):
			var colours: PackedColorArray = source.get_meta(list) as PackedColorArray
			choices[slot] = colours[randi() % colours.size()]
		if choices.has(slot):
			skin.set_shader_parameter("%s_tint" % slot, choices[slot])
	if source.resource_name == "body":
		skin.set_shader_parameter("static_amount", _look.static_amount)
		skin.set_shader_parameter("fade_height", minf(FADE_HEIGHT, _look.height * 0.26) if _look.alpha < 1.0 else 0.0)
	elif source.resource_name == "hair":
		_strands = skin
	_skins.append(skin)
	return skin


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
		&"fur":
			material.set_shader_parameter("strands", 1.0)
		&"wrap":
			# Stretch film: smooth and shiny.
			_set_surface(material, 0.18, 0.5, 0.25)
		&"paper":
			_set_surface(material, 0.9, 0.0, 0.3)
	match slot:
		&"skin":
			_set_surface(material, 0.55, 0.0, 0.35)
		&"cloth", &"trousers":
			_set_surface(material, 0.92, 0.0, 0.8)
			material.set_shader_parameter("weave", 1.0)
		&"hair", &"fur":
			_set_surface(material, 0.45, 0.0, 0.6)
		&"eye", &"glow":
			_set_surface(material, 0.08, 0.0, 0.0)
		&"body":
			_set_surface(material, 0.58, 0.0 if _look.alpha < 1.0 else 0.75, 0.7)
	if slot == &"body":
		material.set_shader_parameter("static_amount", _look.static_amount)
	material.set_shader_parameter("tint", tint)
	_materials[slot] = material
	return material


func _set_surface(material: ShaderMaterial, roughness: float, wetness: float, relief: float) -> void:
	material.set_shader_parameter("roughness", roughness)
	material.set_shader_parameter("wetness", wetness)
	material.set_shader_parameter("relief", relief)
