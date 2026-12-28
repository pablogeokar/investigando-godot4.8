class_name ModelKit
extends RefCounted

# Primitivas unitárias compartilhadas e agrupadas por material em cada maquete.
const GOLD := Color("#d8aa51")
const BRASS := Color("#c29b48")
const WOOD := Color("#3b2618")
const INK := Color("#1d242b")
const CREAM := Color("#ffe2ab")
const WINE := Color("#8b2338")
const LEAF := Color("#267059")
const GLOW := Color("#ffbb60")
enum Shape { BOX, DRUM, BALL, CONE, METAL, LAMP, TAPER, CROWN }
static var _meshes: Dictionary = {}
static var _font: SystemFont
static var _shared_materials: Dictionary[Shader, ShaderMaterial] = {}
var _parts: Dictionary = {}


static func mesh_for(kind: Shape, small := false) -> PrimitiveMesh:
	# Ornamentos estreitos usam menos segmentos. Peças grandes conservam o perfil original.
	var key := int(kind) + (Shape.size() if small else 0)
	if _meshes.has(key):
		return _meshes[key]
	var mesh: PrimitiveMesh
	if kind in [Shape.BOX, Shape.METAL, Shape.LAMP]:
		mesh = BoxMesh.new()
	elif kind == Shape.BALL:
		var sphere := SphereMesh.new()
		sphere.radial_segments = 10 if small else 16
		sphere.rings = 5 if small else 8
		mesh = sphere
	else:
		var cylinder := CylinderMesh.new()
		cylinder.height = 1.0
		cylinder.radial_segments = 12 if small else 24
		cylinder.rings = 1
		if kind == Shape.CONE:
			cylinder.top_radius = 0
		elif kind == Shape.TAPER:
			cylinder.top_radius = 0.32
		elif kind == Shape.CROWN:
			cylinder.bottom_radius = 0.32
		mesh = cylinder
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.roughness = 0.55
	if kind == Shape.METAL:
		mat.metallic = 0.85
		mat.roughness = 0.28
	elif kind == Shape.LAMP:
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mesh.material = mat
	_meshes[key] = mesh
	return mesh


func part(kind: Shape, pos: Vector3, size: Vector3, color: Color, rot := Vector3.ZERO) -> void:
	if not _parts.has(kind):
		_parts[kind] = []
	var basis := Basis.from_euler(rot) * Basis.from_scale(size)
	_parts[kind].append([Transform3D(basis, pos), color])


func box(pos: Vector3, size: Vector3, color: Color, rot := Vector3.ZERO) -> void:
	part(Shape.BOX, pos, size, color, rot)


func disc(pos: Vector3, diameter: float, height: float, color: Color, kind := Shape.DRUM) -> void:
	part(kind, pos, Vector3(diameter, height, diameter), color)


func beam(a: Vector3, b: Vector3, width: float, color: Color) -> void:
	var axis := b - a
	var rot := Quaternion(Vector3.UP, axis.normalized()).get_euler()
	box((a + b) / 2, Vector3(width, axis.length(), width), color, rot)


func build(parent: Node3D, material: Material = null, shadows := true) -> void:
	for kind: int in _parts:
		var pieces: Array = _parts[kind]
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.use_colors = true
		var small := kind not in [Shape.BOX, Shape.METAL, Shape.LAMP]
		if small:
			for piece: Array in pieces:
				var basis: Basis = piece[0].basis
				if maxf(basis.x.length_squared(), basis.z.length_squared()) > 0.36:
					small = false
					break
		batch.mesh = mesh_for(kind, small)
		batch.instance_count = pieces.size()
		for i: int in range(pieces.size()):
			batch.set_instance_transform(i, pieces[i][0])
			batch.set_instance_color(i, pieces[i][1])
		var node := MultiMeshInstance3D.new()
		node.name = Shape.keys()[kind]
		node.multimesh = batch
		node.material_override = material
		if not shadows or kind == Shape.LAMP:
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(node)
	_parts.clear()


static func label(parent: Node3D, value: String, pos: Vector3, height: float,
		color := CREAM, tilt := -PI / 2) -> Label3D:
	if not _font:
		_font = SystemFont.new()
		_font.font_names = PackedStringArray(["Georgia", "Liberation Serif", "DejaVu Serif"])
		_font.font_weight = 700
	var text := Label3D.new()
	text.font = _font
	text.font_size = 96
	text.pixel_size = height / 96.0
	text.outline_size = 5
	text.modulate = color
	text.text = value
	text.position = pos
	text.rotation.x = tilt
	text.double_sided = false
	text.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	text.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	parent.add_child(text)
	return text


static func surface(parent: Node3D, pos: Vector3, size: Vector2, shader: Shader) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = size
	# Pisos e portais têm parâmetros individuais. Água e fogo são imutáveis.
	var shared := shader in [preload("res://assets/shaders/water_caustics.gdshader"),
			preload("res://assets/shaders/fire_flicker.gdshader")]
	var material: ShaderMaterial = _shared_materials.get(shader)
	if not material:
		material = ShaderMaterial.new()
		material.shader = shader
		if shared:
			_shared_materials[shader] = material
	plane.material = material
	node.mesh = plane
	node.position = pos
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)
	return node


# Os GLB da mansão usam a origem da peça como ponto de encaixe.
static func decor(parent: Node3D, scene: PackedScene, point: Vector3, size := Vector3.ONE) -> Node3D:
	var piece := scene.instantiate() as Node3D
	piece.position = point
	piece.scale = size
	parent.add_child(piece)
	return piece


# As três lâminas de água acompanham a escala da fonte no tabuleiro e nas salas.
static func fountain(parent: Node3D, point: Vector3, size := Vector3.ONE) -> void:
	var fixture := decor(parent, preload("res://assets/models/scenery/fonte.glb"), point, size)
	for level: int in range(3):
		var center := Vector3.UP * (0.56 + level * 0.73)
		var water := surface(fixture, center, Vector2.ONE, preload("res://assets/shaders/water_caustics.gdshader"))
		var basin := CylinderMesh.new()
		basin.top_radius = 1.58 - level * 0.54
		basin.bottom_radius = basin.top_radius
		basin.height = 0.023
		basin.material = water.mesh.material
		water.mesh = basin
