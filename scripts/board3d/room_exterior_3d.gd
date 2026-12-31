class_name RoomExterior3D
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
const WATER = preload("res://assets/shaders/board_water.gdshader")
const CUTAWAY = preload("res://assets/shaders/wall_cutaway.gdshader")
const FURNITURE := {
	&"jardim_de_inverno": preload("res://assets/models/mansion/jardim_de_inverno.glb"),
	&"salao_de_festas": preload("res://assets/models/mansion/salao_de_festas.glb"),
	&"sala_de_musica": preload("res://assets/models/mansion/sala_de_musica.glb"),
	&"area_da_piscina": preload("res://assets/models/mansion/area_da_piscina.glb"),
	&"sala_de_jantar": preload("res://assets/models/mansion/sala_de_jantar.glb"),
	&"adega": preload("res://assets/models/mansion/adega.glb"),
	&"quarto_principal": preload("res://assets/models/mansion/quarto_principal.glb"),
	&"biblioteca": preload("res://assets/models/mansion/biblioteca.glb"),
	&"escritorio": preload("res://assets/models/mansion/escritorio.glb"),
	&"cozinha": preload("res://assets/models/mansion/cozinha.glb"),
	&"hall_central": preload("res://assets/models/mansion/hall_central.glb"),
}
var weapon_slots: Array[Vector3] = []
var data: RoomData
var hatch: SecretHatch
var plaque := Node3D.new()
var previewing_exit := false:
	set(value):
		previewing_exit = value
		plaque.visible = not value and _detail > 0.01
var _detail := 1.0
var occupants := Node3D.new()
var caption: Label3D
var _pins: Array[StringName] = []
var _x: float
var _z: float
var _glass: StandardMaterial3D
var _glass_opacity: float


func setup(room: RoomData) -> void:
	data = room
	name = room.id
	_x = room.bounds.size.x * 0.5
	_z = room.bounds.size.y * 0.5
	position = BoardLayout.grid_to_world(room.bounds.position) + Vector3(_x - 0.5, 0, _z - 0.5)
	var model := K.decor(self, FURNITURE[room.id], Vector3.ZERO)
	model.name = "Furniture"
	for i in range(8):
		var slot := model.get_node("Evidence_%s_%d" % [room.id, i]) as Node3D
		weapon_slots.append(slot.position)
	for marker: Node3D in model.find_children("TableLamp*", "Node3D", false, false):
		Atmosphere.halo(marker, Vector3.ZERO, Vector2.ONE * 0.74, Color(Atmosphere.AMBER, 0.34), 0.04)
	_finish(model.get_node("Walls_" + str(room.id)) as MeshInstance3D, true)
	_finish(model.get_node("Furnishings_" + str(room.id)) as MeshInstance3D, false)
	for marker: Node3D in model.find_children("Sconce*", "Node3D", false, false):
		Atmosphere.halo(marker, Vector3(0, 0, 0.1), Vector2.ONE * 1.18,
				Color(Atmosphere.AMBER, 0.49), 0.05)
	if room.id != &"area_da_piscina":
		var light := OmniLight3D.new()
		light.position = Vector3(0, 1.87, -_z + 0.91)
		light.light_color = Atmosphere.AMBER
		light.light_energy = 0.44
		light.omni_range = 3.65
		add_child(light)
	match room.id:
		&"hall_central":
			_fountain_water(1.15, 0.62, 0.53)
		&"jardim_de_inverno":
			_fountain_water(0, 0.546, 0.51)
			var roof := model.get_node("Canopy") as MeshInstance3D
			_glass = roof.get_active_material(0).duplicate()
			_glass_opacity = _glass.albedo_color.a
			roof.material_override = _glass
		&"area_da_piscina":
			K.surface(self, Vector3(0, 0.074, -0.68), Vector2(3.12, 2.92), WATER)
		&"biblioteca", &"sala_de_musica":
			var x := -2.39 if room.id == &"biblioteca" else 0.0
			Atmosphere.halo(self, Vector3(x, 0.51, -_z + 0.66), Vector2(1.4, 1.19),
					Color(Atmosphere.AMBER, 0.42), 0.15)
		&"salao_de_festas":
			Atmosphere.halo(self, Vector3(0, 1.84, -_z + 1.24), Vector2(2.42, 1.85),
					Color(Atmosphere.AMBER, 0.2))
	if not room.secret_target.is_empty():
		hatch = SecretHatch.new()
		hatch.name = "SecretHatch"
		add_child(hatch)
		hatch.setup(data)
	_sign()


func update_view(view: Transform3D, detail: float) -> void:
	# No plano próximo, o vidro da estufa e as placas podem encobrir o corredor.
	if _glass:
		_glass.albedo_color.a = _glass_opacity * detail
	_detail = detail
	plaque.visible = not previewing_exit and detail > 0.01
	if detail > 0.01:
		var gap := view.origin.distance_to(plaque.global_position)
		plaque.global_basis = view.basis.scaled(Vector3.ONE * detail * clampf(gap / 18.0, 0.55, 1.0))


func _finish(part: MeshInstance3D, is_wall: bool) -> void:
	# Os GLBs separam a pintura por vértice das superfícies luminosas.
	for i: int in range(part.mesh.get_surface_count()):
		var finish := part.get_active_material(i) as StandardMaterial3D
		var mat := ShaderMaterial.new()
		mat.shader = CUTAWAY
		mat.set_shader_parameter("half_size", Vector2(_x, _z))
		mat.set_shader_parameter("cutaway", is_wall)
		mat.set_shader_parameter("grain", preload("res://assets/textures/board/wood_table_001.jpg"))
		if finish.emission_enabled:
			mat.set_shader_parameter("glow", finish.emission)
			mat.set_shader_parameter("strength", finish.emission_energy_multiplier)
		part.set_surface_override_material(i, mat)


func _fountain_water(z: float, radius_scale: float, height_scale: float) -> void:
	# Mesmos três níveis da fonte esculpida em scenery.fountain, já incluída no GLB.
	var material := ShaderMaterial.new()
	material.shader = WATER
	for level: int in range(3):
		var basin := CylinderMesh.new()
		basin.top_radius = (1.58 - level * 0.54) * radius_scale
		basin.bottom_radius = basin.top_radius
		basin.height = 0.012
		basin.material = material
		var water := MeshInstance3D.new()
		water.mesh = basin
		water.position = Vector3(0, 0.068 + (0.56 + level * 0.73) * height_scale, z)
		water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(water)


func _sign() -> void:
	plaque.name = "Nameplate"
	# Compensa as paredes altas entre salas vizinhas na vista inicial.
	var lift: float = {&"sala_de_musica": 0.64, &"sala_de_jantar": 0.18,
			&"area_da_piscina": 0.23, &"salao_de_festas": 0.16}.get(data.id, 0.0)
	var inset := 0.04 if data.id == &"jardim_de_inverno" else 0.3
	plaque.position = Vector3(0, 0.65 + lift, _z - inset - lift * 0.41)
	add_child(plaque)
	caption = K.label(plaque, data.display_name.to_upper(), Vector3(0, 0, 0.076),
			0.408, Color("#241610"), 0)
	caption.outline_size = 0
	var text_width := caption.font.get_string_size(caption.text,
			HORIZONTAL_ALIGNMENT_LEFT, -1, caption.font_size).x * caption.pixel_size
	var width := clampf(text_width + 0.74, 1.9, _x * 2 - 0.22)
	if text_width > width - 0.74:
		caption.pixel_size *= (width - 0.74) / text_width
	var plate := K.decor(plaque, preload("res://assets/models/board/placa.glb"),
			Vector3.ZERO, Vector3(width / 4.0, 1, 0.94))
	plate.rotation.x = PI / 2
	for mesh: MeshInstance3D in plate.find_children("*", "MeshInstance3D", true, false):
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var finish := mesh.get_active_material(0).duplicate() as StandardMaterial3D
		finish.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		finish.albedo_color = Color("#ebddc2")
		mesh.material_override = finish
	occupants.position = Vector3(width * 0.5, 0.33, 0.09)
	plaque.add_child(occupants)


func set_badges(ids: Array[StringName]) -> void:
	if _pins == ids:
		return
	_pins = ids.duplicate()
	for child: Node in occupants.get_children():
		child.free()
	var kit := K.new()
	for i: int in range(ids.size()):
		var p := Vector3(-0.18 - i * 0.36, 0, 0)
		var accent: Color = AssetRegistry.cards[ids[i]].accent_color
		kit.disc(p, 0.36, 0.36, K.GOLD, K.Shape.BALL)
		kit.disc(p + Vector3(0, 0, 0.065), 0.31, 0.31, accent, K.Shape.BALL)
	kit.build(occupants, null, false)
