class_name ShaderWarmup
extends Node3D
## Draws every shader that first turns up in the middle of a night once, too small to see, while the
## store loads. Otherwise the picture freezes for a moment when the graphics driver first meets one.

const FRAMES: int = 3
const SIZE: float = 0.004

@export var shaders: Array[Shader] = []
## Any body with a skeleton: moving a skin takes a shader too.
@export var skinned: PackedScene


func _ready() -> void:
	var mesh: BoxMesh = BoxMesh.new()
	mesh.size = Vector3.ONE * SIZE
	for index: int in shaders.size():
		var material: ShaderMaterial = ShaderMaterial.new()
		material.shader = shaders[index]
		var dot: MeshInstance3D = MeshInstance3D.new()
		dot.mesh = mesh
		dot.material_override = material
		dot.position.x = index * SIZE * 2.0
		add_child(dot)
	var body: Node3D = skinned.instantiate() as Node3D
	body.scale = Vector3.ONE * SIZE
	add_child(body)
	# Monsters glow, and walls lit by a lamp without shadows are drawn by yet another shader.
	var lamp: OmniLight3D = OmniLight3D.new()
	lamp.light_energy = 0.01
	lamp.position.z = -2.0
	add_child(lamp)
	for frame: int in FRAMES:
		await get_tree().process_frame
		var camera: Camera3D = get_viewport().get_camera_3d()
		if camera != null:
			global_transform = camera.global_transform.translated_local(Vector3(0.0, 0.0, -0.6))
	queue_free()
