class_name RoomFurnishings
extends RefCounted

# A cena de cada sala traz seu próprio GLB pelo carregamento assíncrono da transição.
const FINISH = preload("res://assets/shaders/interior_finish.gdshader")
const WATER = preload("res://assets/shaders/board_water.gdshader")
const GRAIN = preload("res://assets/textures/board/wood_table_001.jpg")
static var _varnish: ShaderMaterial
var left: MeshInstance3D
var right: MeshInstance3D


static func varnish() -> ShaderMaterial:
	if not _varnish:
		_varnish = ShaderMaterial.new()
		_varnish.shader = FINISH
		_varnish.set_shader_parameter("grain", GRAIN)
	return _varnish


static func complete(root: Node3D, id: StringName) -> bool:
	var interior := root.get_node_or_null("Geometry/Interior")
	if not interior:
		return false
	for part: String in ["Shell", "Floor", "Furniture", "LeftDisplay", "RightDisplay"]:
		if not interior.get_node_or_null(part + "_" + str(id)) is MeshInstance3D:
			return false
	# Antes de _ready a folha ainda está no GLB. Depois ela acompanha a dobradiça.
	var leaf := "Leaf_" + str(id)
	return (interior.get_node_or_null(leaf) is MeshInstance3D or
			root.get_node_or_null("DoorExit/HingePivot/" + leaf) is MeshInstance3D)


func setup(root: Node3D, id: StringName) -> void:
	var interior: Node3D = root.get_node("Geometry/Interior")
	var lighting: Node3D = root.get_node("Lighting")
	var exit: Node3D = root.get_node("DoorExit")
	var leaf: MeshInstance3D = interior.get_node("Leaf_" + str(id))
	left = interior.get_node("LeftDisplay_" + str(id))
	right = interior.get_node("RightDisplay_" + str(id))
	left.hide()
	right.hide()
	for part: MeshInstance3D in [interior.get_node("Shell_" + str(id)),
			interior.get_node("Furniture_" + str(id)), leaf, left, right]:
		for i: int in range(part.mesh.get_surface_count()):
			# Lâmpadas e chamas conservam a emissão do Blender.
			var material := part.get_active_material(i) as StandardMaterial3D
			if not material.emission_enabled:
				part.set_surface_override_material(i, varnish())
	var water := interior.get_node_or_null("Water_" + str(id)) as MeshInstance3D
	if water:
		var ripples := ShaderMaterial.new()
		ripples.shader = WATER
		water.material_override = ripples
		water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# A origem da folha exportada coincide com o eixo de rotação da dobradiça.
	var hinge: Node3D = exit.get_node("HingePivot")
	exit.transform = leaf.transform * hinge.transform.affine_inverse()
	leaf.reparent(hinge)
	_light_room(lighting, interior, id)
	Atmosphere.particles(lighting, "Dust", Vector3(0, 2.6, -0.5), Vector3(6, 2.4, 5),
			Color("#ffe5ab84"), 154, 6.0, 0.17)


func show_displays(weapons: Dictionary[StringName, Node3D]) -> void:
	left.hide()
	right.hide()
	for item: Node3D in weapons.values():
		if item.position.x < 0:
			left.show()
		else:
			right.show()


func _light_room(lighting: Node3D, interior: Node3D, id: StringName) -> void:
	var garden := id in [&"jardim_de_inverno", &"area_da_piscina"]
	var cellar := id == &"adega"
	var key := Color("#c8dfed") if garden else Color("#ffe2bd")
	_light(lighting, Vector3(-1.3, 5.45, -1.6), key, 1.42 if cellar else 1.85, 11.6, true)
	_light(lighting, Vector3(-0.25, 2.75, 3.76), Color("#ffe8d5"), 2.55, 6.6)
	for side: int in [-1, 1]:
		var tint := Color("#a5d3ec") if garden else Color("#ffc583")
		_light(lighting, Vector3(4.03 * side, 3.26, -5.26), tint, 1.48, 5.75)
	for marker: Node3D in interior.find_children("Sconce_*", "Node3D", false, false):
		var pos := marker.position
		var chandelier := pos.y > 4.0 and absf(pos.x) < 1.0
		var size := 3.9 if chandelier else 1.94
		Atmosphere.halo(lighting, pos + Vector3.BACK * 0.17, Vector2.ONE * size,
				Color(Atmosphere.AMBER, 0.41), 0.055)
		if chandelier:
			_light(lighting, pos + Vector3.DOWN * 0.68, Atmosphere.AMBER, 0.86, 5.28)
	for marker: Node3D in interior.find_children("TableLamp_*", "Node3D", false, false):
		var pos := marker.position
		Atmosphere.halo(lighting, pos + Vector3.BACK * 0.31, Vector2.ONE * 1.68,
				Color(Atmosphere.AMBER, 0.28))
		_light(lighting, pos + Vector3.DOWN * 0.15, Atmosphere.AMBER, 1.36, 2.25)
	for marker: Node3D in interior.find_children("Hearth_*", "Node3D", false, false):
		Atmosphere.fireplace(lighting, marker.position)
		var flame := ModelKit.surface(lighting, marker.position + Vector3.BACK * 0.12,
				Vector2(1.53, 1.05), preload("res://assets/shaders/fire_flicker.gdshader"))
		flame.rotation.x = PI / 2.0


func _light(parent: Node3D, point: Vector3, tint: Color, power: float, radius: float,
		shadows := false) -> void:
	var light := OmniLight3D.new()
	light.position = point
	light.light_color = tint
	light.light_energy = power
	light.omni_range = radius
	light.shadow_enabled = shadows
	light.shadow_bias = 0.022
	light.shadow_normal_bias = 0.45
	parent.add_child(light)
