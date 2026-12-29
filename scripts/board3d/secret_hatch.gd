class_name SecretHatch
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
var pivot := Node3D.new()
var portal: ShaderMaterial
var beam := MeshInstance3D.new()
var halo: MeshInstance3D
var _active := false
var _caption: Label3D
var _glow: MeshInstance3D
var target: StringName
var motion: Tween


func setup(room: RoomData) -> void:
	target = room.secret_target
	global_position = BoardLayout.grid_to_world(room.hatch_cell, 0.08)
	var kit := K.new()
	pivot.name = "HingePivot"
	pivot.position.z = -0.47
	add_child(pivot)
	kit.disc(Vector3.ZERO, 1.16, 0.05, K.BRASS)
	kit.disc(Vector3.UP * 0.04, 1.05, 0.04, room.passage_color)
	kit.build(self)
	kit.disc(Vector3(0, 0.08, 0.47), 0.98, 0.07, K.WOOD)
	kit.build(pivot)
	_glow = K.surface(self, Vector3.UP * 0.125, Vector2.ONE * 1.41, preload("res://assets/shaders/secret_portal.gdshader"))
	portal = _glow.mesh.material
	portal.set_shader_parameter("tint", room.passage_color)
	K.label(pivot, room.passage_pair, Vector3(0, 0.15, 0.47), 0.46, room.passage_color)
	_caption = K.label(self, "⇄ " + AssetRegistry.board.rooms[target].display_name.to_upper(),
			Vector3(0, 0.48, 0), 0.21, room.passage_color, 0)
	_caption.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_caption.outline_size = 22
	var column := CylinderMesh.new()
	column.height = 2.6
	column.cap_top = false
	column.cap_bottom = false
	var shaft := ShaderMaterial.new()
	shaft.shader = preload("res://assets/shaders/portal_beam.gdshader")
	shaft.set_shader_parameter("tint", room.passage_color)
	column.material = shaft
	beam.mesh = column
	beam.position.y = 1.3
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	beam.hide()
	add_child(beam)
	halo = Atmosphere.halo(self, Vector3.UP * 0.29, Vector2(2.44, 1.52), Color(room.passage_color, 0.38), 0.13)
	Atmosphere.particles(self, "Sparks", Vector3.UP * 0.15, Vector3(0.44, 0.02, 0.44), room.passage_color, 12, 1.7, 0.62)
	set_active(false)


func set_active(active: bool) -> void:
	_active = active
	halo.visible = active or beam.visible
	_caption.visible = halo.visible
	_glow.visible = halo.visible
	$Sparks.emitting = halo.visible
	portal.set_shader_parameter("speed", 2.6 if active else 1.0)


func open_lid(value: bool, duration := 0.55) -> Tween:
	if motion and motion.is_valid():
		motion.kill()
	beam.visible = value
	set_active(_active)
	motion = create_tween().set_trans(Tween.TRANS_SINE)
	motion.tween_property(pivot, "rotation:x", -1.55 if value else 0.0, duration)
	return motion
