class_name EntityVisual
extends Node3D
## Builds a graybox body from an EntityAppearance. Faces -Z.

const PSX_SHADER: Shader = preload("res://assets/shaders/psx_surface.gdshader")
const LAYER_BOTH: int = 1
const LAYER_CAMERA_ONLY: int = 2
const LAYER_EYE_ONLY: int = 4
const CLOTHES: Array[Color] = [
	Color(0.25, 0.3, 0.42), Color(0.42, 0.2, 0.2), Color(0.25, 0.36, 0.27),
	Color(0.45, 0.4, 0.3), Color(0.2, 0.2, 0.22), Color(0.4, 0.4, 0.45)
]
const SKIN: Array[Color] = [
	Color(0.85, 0.68, 0.56), Color(0.68, 0.5, 0.38), Color(0.45, 0.31, 0.22), Color(0.78, 0.6, 0.45)
]
const HAIR: Array[Color] = [Color(0.08, 0.07, 0.06), Color(0.3, 0.2, 0.12), Color(0.5, 0.48, 0.45)]

var is_walking: bool = false

var _appearance: EntityAppearance
var _eye_material: StandardMaterial3D
var _walk_time: float = 0.0


func _process(delta: float) -> void:
	if is_walking and _appearance != null and not _appearance.glides:
		_walk_time += delta * 8.0
		position.y = absf(sin(_walk_time)) * 0.05
		rotation.z = sin(_walk_time) * 0.03
	else:
		position.y = 0.0
		rotation.z = 0.0


func build(appearance: EntityAppearance) -> void:
	_appearance = appearance
	_eye_material = StandardMaterial3D.new()
	_eye_material.albedo_color = appearance.eye_color
	_eye_material.emission = appearance.eye_color
	_eye_material.emission_energy_multiplier = 3.0
	_eye_material.emission_enabled = appearance.eyes_glow
	match appearance.shape:
		EntityAppearance.Shape.HUMANOID:
			_build_humanoid(appearance)
		EntityAppearance.Shape.CRAWLER:
			_build_crawler(appearance)
		EntityAppearance.Shape.HULK:
			_build_hulk(appearance)


func set_lit(is_lit: bool) -> void:
	if _appearance.eyes_glow_when_lit:
		_eye_material.emission_enabled = is_lit
		_eye_material.albedo_color = Color.WHITE if is_lit else _appearance.eye_color
		_eye_material.emission = Color(0.7, 1.0, 0.8)


func set_visibility(to_eye: bool, to_camera: bool) -> void:
	var layer: int = LAYER_BOTH
	if not to_eye:
		layer = LAYER_CAMERA_ONLY
	elif not to_camera:
		layer = LAYER_EYE_ONLY
	for node: Node in find_children("*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).layers = layer


func _build_humanoid(look: EntityAppearance) -> void:
	var body: Color = look.body_color
	var skin: Color = look.skin_color
	var hair: Color = HAIR[0]
	var h: float = look.height
	if look.random_clothes:
		body = CLOTHES.pick_random() as Color
		skin = SKIN.pick_random() as Color
		hair = HAIR.pick_random() as Color
		h *= randf_range(0.93, 1.06)
	var trousers: Color = body.darkened(0.45)
	for side: float in [-1.0, 1.0]:
		_box(Vector3(side * 0.09 * h / 1.75, h * 0.23, 0.0), Vector3(0.13, h * 0.46, 0.16), trousers)
		var arm: float = h * (0.62 if look.features.has(&"long_arms") else 0.38)
		_box(Vector3(side * h * 0.155, h * 0.8 - arm * 0.4, 0.0), Vector3(0.09, arm * 0.8, 0.11), body)
		_box(Vector3(side * h * 0.155, h * 0.8 - arm * 0.9, 0.0), Vector3(0.08, arm * 0.2, 0.09), skin)
	_box(Vector3(0.0, h * 0.63, 0.0), Vector3(h * 0.23, h * 0.36, 0.22), body)
	if look.features.has(&"apron"):
		_box(Vector3(0.0, h * 0.52, -0.12), Vector3(h * 0.2, h * 0.4, 0.02), Color(0.5, 0.45, 0.35))

	var head: Node3D = Node3D.new()
	head.position = Vector3(0.0, h * 0.82, 0.0)
	if look.features.has(&"tilted_head"):
		head.rotation.z = 0.5
	add_child(head)
	var s: float = h * 0.13
	_box(Vector3(0.0, s * 0.65, 0.0), Vector3(s, s * 1.25, s), skin, head)
	if not look.features.has(&"no_face"):
		_box(Vector3(0.0, s * 1.3, s * 0.08), Vector3(s * 1.1, s * 0.3, s * 1.1), hair, head)
		for side: float in [-1.0, 1.0]:
			_eye(Vector3(side * s * 0.24, s * 0.8, -s * 0.51), s * 0.16, head)
		var smile: float = 0.8 if look.features.has(&"wide_smile") else 0.35
		_box(Vector3(0.0, s * 0.35, -s * 0.5), Vector3(s * smile, s * 0.09, 0.02), Color(0.2, 0.05, 0.05), head)
	if look.features.has(&"long_hair"):
		_box(Vector3(0.0, s * 0.35, -s * 0.52), Vector3(s * 0.75, s * 1.9, 0.03), Color(0.03, 0.03, 0.03), head)
		_box(Vector3(0.0, 0.0, s * 0.5), Vector3(s * 1.2, s * 2.6, 0.06), Color(0.03, 0.03, 0.03), head)


func _build_crawler(look: EntityAppearance) -> void:
	_box(Vector3(0.0, 0.42, 0.1), Vector3(0.4, 0.24, 1.0), look.body_color)
	_box(Vector3(0.0, 0.5, -0.55), Vector3(0.24, 0.22, 0.3), look.skin_color)
	for side: float in [-1.0, 1.0]:
		_eye(Vector3(side * 0.07, 0.54, -0.71), 0.05, self)
		for z: float in [-0.3, 0.1, 0.5]:
			_box(Vector3(side * 0.34, 0.5, z), Vector3(0.4, 0.06, 0.06), look.skin_color)
			_box(Vector3(side * 0.53, 0.25, z), Vector3(0.05, 0.5, 0.05), look.skin_color)


func _build_hulk(look: EntityAppearance) -> void:
	var h: float = look.height
	_box(Vector3(0.0, h * 0.55, 0.0), Vector3(1.0, h * 0.7, 0.6), look.body_color)
	_box(Vector3(0.0, h * 0.95, -0.15), Vector3(0.35, 0.3, 0.35), look.skin_color)
	for side: float in [-1.0, 1.0]:
		_eye(Vector3(side * 0.09, h * 0.97, -0.34), 0.05, self)
		_box(Vector3(side * 0.62, h * 0.4, -0.1), Vector3(0.24, h * 0.75, 0.28), look.body_color)
		_box(Vector3(side * 0.28, h * 0.12, 0.0), Vector3(0.32, h * 0.24, 0.36), look.body_color.darkened(0.3))


func _eye(at: Vector3, size: float, parent: Node3D) -> void:
	_mesh(at, Vector3(size, size, 0.02), _eye_material, parent)


func _box(at: Vector3, size: Vector3, color: Color, parent: Node3D = self) -> void:
	if _appearance.alpha < 1.0:
		var ghostly: StandardMaterial3D = StandardMaterial3D.new()
		ghostly.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		ghostly.albedo_color = Color(color, _appearance.alpha)
		ghostly.emission_enabled = true
		ghostly.emission = color * 0.25
		_mesh(at, size, ghostly, parent)
		return
	var solid: ShaderMaterial = ShaderMaterial.new()
	solid.shader = PSX_SHADER
	solid.set_shader_parameter("albedo", color)
	_mesh(at, size, solid, parent)


func _mesh(at: Vector3, size: Vector3, material: Material, parent: Node3D) -> void:
	var mesh: BoxMesh = BoxMesh.new()
	mesh.size = size
	var instance: MeshInstance3D = MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material
	instance.position = at
	parent.add_child(instance)
