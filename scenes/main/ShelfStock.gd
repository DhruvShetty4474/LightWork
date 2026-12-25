@tool
class_name ShelfStock
extends MultiMeshInstance3D
## Fills shelves with low-poly products, grouped side by side like a real shop.

enum Shape { BOX, BOTTLE, CAN, BAG }

@export var stock_seed: int = 1
@export var shape: Shape = Shape.BOX
@export var shelf_length: float = 4.0
@export var spacing: float = 0.17
## Height of each shelf surface.
@export var tier_heights: PackedFloat32Array = [0.27, 0.72, 1.17]
## Local Z position of each row of products.
@export var rows: PackedFloat32Array = [-0.26, 0.26]
@export var min_size: Vector3 = Vector3(0.11, 0.16, 0.12)
@export var max_size: Vector3 = Vector3(0.15, 0.3, 0.18)
## How many identical products stand next to each other.
@export var facings: int = 4
@export_range(0.0, 1.0) var fill: float = 0.9
## Ignores room lighting, for products inside lit fridges.
@export var self_lit: bool = false
@export var colors: PackedColorArray = [
	Color(0.72, 0.16, 0.12), Color(0.85, 0.62, 0.15), Color(0.13, 0.36, 0.62),
	Color(0.2, 0.5, 0.26), Color(0.82, 0.8, 0.74), Color(0.8, 0.38, 0.12), Color(0.42, 0.2, 0.5),
]


func _ready() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = stock_seed
	var items: Array[Transform3D] = []
	var tints: PackedColorArray = []
	for height: float in tier_heights:
		for row: float in rows:
			var size: Vector3 = Vector3.ONE
			var tint: Color = Color.WHITE
			for slot: int in int(shelf_length / spacing):
				if slot % facings == 0:
					size = min_size.lerp(max_size, rng.randf())
					tint = colors[rng.randi() % colors.size()]
				if rng.randf() > fill:
					continue
				var x: float = (slot + 0.5) * spacing - shelf_length * 0.5
				items.append(Transform3D(Basis.from_scale(size), Vector3(x, height, row)))
				tints.append(tint)
	var material: StandardMaterial3D = StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.roughness = 1.0
	if self_lit:
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material_override = material
	var stock: MultiMesh = MultiMesh.new()
	stock.transform_format = MultiMesh.TRANSFORM_3D
	stock.use_colors = true
	stock.mesh = _build_mesh()
	stock.instance_count = items.size()
	for i: int in items.size():
		stock.set_instance_transform(i, items[i])
		stock.set_instance_color(i, tints[i])
	multimesh = stock


## Profile points are (radius, height, brightness); bright bands read as labels.
func _get_profile() -> PackedVector3Array:
	match shape:
		Shape.BOTTLE:
			return [Vector3(0.5, 0, 0.55), Vector3(0.5, 0.2, 1.0), Vector3(0.5, 0.5, 0.55),
				Vector3(0.45, 0.65, 0.5), Vector3(0.17, 0.86, 0.9), Vector3(0.17, 1, 0.9)]
		Shape.CAN:
			return [Vector3(0.42, 0, 0.6), Vector3(0.5, 0.07, 1.0), Vector3(0.5, 0.92, 0.6), Vector3(0.42, 1, 0.6)]
		Shape.BAG:
			return [Vector3(0.38, 0, 0.7), Vector3(0.5, 0.2, 1.0), Vector3(0.5, 0.7, 0.75), Vector3(0.36, 1, 0.7)]
	return [Vector3(0.5, 0, 0.6), Vector3(0.5, 0.25, 1.0), Vector3(0.5, 0.75, 0.6), Vector3(0.5, 1, 0.6)]


func _build_mesh() -> ArrayMesh:
	var profile: PackedVector3Array = _get_profile()
	var round_shape: bool = shape == Shape.BOTTLE or shape == Shape.CAN
	var sides: int = 7 if round_shape else 4
	var stretch: float = 1.0 if round_shape else sqrt(2.0)
	var tool: SurfaceTool = SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_smooth_group(-1)
	for side: int in sides:
		var a: float = (side + 0.5) * TAU / sides
		var b: float = (side + 1.5) * TAU / sides
		var dir_a: Vector3 = Vector3(cos(a), 0, sin(a)) * stretch
		var dir_b: Vector3 = Vector3(cos(b), 0, sin(b)) * stretch
		for i: int in profile.size() - 1:
			var low: Vector3 = profile[i]
			var high: Vector3 = profile[i + 1]
			tool.set_color(Color(low.z, low.z, low.z))
			var corners: PackedVector3Array = [
				dir_a * low.x + Vector3.UP * low.y, dir_b * low.x + Vector3.UP * low.y,
				dir_b * high.x + Vector3.UP * high.y, dir_a * high.x + Vector3.UP * high.y,
			]
			for index: int in [0, 1, 2, 0, 2, 3]:
				tool.add_vertex(corners[index])
		var top: Vector3 = profile[profile.size() - 1]
		tool.set_color(Color(top.z, top.z, top.z))
		tool.add_vertex(dir_a * top.x + Vector3.UP)
		tool.add_vertex(dir_b * top.x + Vector3.UP)
		tool.add_vertex(Vector3.UP)
	tool.generate_normals()
	return tool.commit()
