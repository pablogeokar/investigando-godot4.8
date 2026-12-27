class_name SecretHatch
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
var pivot := Node3D.new()
var portal: ShaderMaterial
var beam := MeshInstance3D.new()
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
	kit.disc(Vector3(0, 0.08, 0.47), 0.98, 0.07, K.INK)
	kit.build(pivot)
	var glow := K.surface(self, Vector3.UP * 0.125, Vector2.ONE * 1.41, preload("res://assets/shaders/secret_portal.gdshader"))
	portal = glow.mesh.material
	portal.set_shader_parameter("tint", room.passage_color)
	K.label(pivot, room.passage_pair, Vector3(0, 0.15, 0.47), 0.46, room.passage_color)
	var caption := K.label(self, "⇄ " + AssetRegistry.board.rooms[target].display_name.to_upper(),
			Vector3(0, 0.48, 0), 0.21, room.passage_color, 0)
	caption.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	caption.outline_size = 22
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
	var sparks := GPUParticles3D.new()
	sparks.amount = 12
	sparks.lifetime = 1.7
	var process := ParticleProcessMaterial.new()
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	process.emission_ring_axis = Vector3.UP
	process.emission_ring_radius = 0.51
	process.emission_ring_inner_radius = 0.4
	process.gravity = Vector3(0, 0.6, 0)
	sparks.process_material = process
	var dot := SphereMesh.new()
	dot.radius = 0.023
	dot.height = 0.046
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = room.passage_color
	dot.material = mat
	sparks.draw_pass_1 = dot
	add_child(sparks)


func set_active(active: bool) -> void:
	portal.set_shader_parameter("speed", 2.6 if active else 1.0)


func open_lid(value: bool, duration := 0.55) -> Tween:
	if motion and motion.is_valid():
		motion.kill()
	beam.visible = value
	motion = create_tween().set_trans(Tween.TRANS_SINE)
	motion.tween_property(pivot, "rotation:x", -1.55 if value else 0.0, duration)
	return motion
