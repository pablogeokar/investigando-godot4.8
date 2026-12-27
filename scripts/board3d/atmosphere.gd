class_name Atmosphere
extends RefCounted

const AMBER := Color("#ffc277")
static var _motes: Dictionary[bool, QuadMesh] = {}


static func halo(parent: Node3D, point: Vector3, size: Vector2, tint: Color, pulse := 0.0) -> MeshInstance3D:
	var sprite := MeshInstance3D.new()
	sprite.name = "Halo"
	var quad := QuadMesh.new()
	quad.size = size
	var material := ShaderMaterial.new()
	material.shader = preload("res://assets/shaders/soft_light.gdshader")
	material.set_shader_parameter("tint", tint)
	material.set_shader_parameter("pulse", pulse)
	quad.material = material
	sprite.mesh = quad
	sprite.position = point
	sprite.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(sprite)
	return sprite


static func particles(parent: Node3D, tag: String, point: Vector3, extent: Vector3,
		color: Color, count: int, lifetime: float, rise: float) -> GPUParticles3D:
	var dust := GPUParticles3D.new()
	dust.name = tag
	dust.position = point
	dust.amount = count
	dust.lifetime = lifetime
	# Evita simular 117 passos de poeira de uma só vez na entrada de cada sala.
	dust.preprocess = minf(0.5, lifetime * 0.65)
	dust.fixed_fps = 30
	dust.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dust.visibility_aabb = AABB(-extent - Vector3.ONE, extent * 2 + Vector3.ONE * 2 + Vector3.UP * rise * lifetime)
	var motion := ParticleProcessMaterial.new()
	motion.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	motion.emission_box_extents = extent
	motion.gravity = Vector3.ZERO
	motion.direction = Vector3.UP
	motion.spread = 24.0
	motion.initial_velocity_min = rise * 0.45
	motion.initial_velocity_max = rise
	motion.scale_min = 0.4
	motion.scale_max = 1.0
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0, 0.17, 0.68, 1])
	fade.colors = PackedColorArray([Color(color, 0), color, color, Color(color, 0)])
	motion.color_ramp = GradientTexture1D.new()
	motion.color_ramp.gradient = fade
	dust.process_material = motion
	dust.draw_pass_1 = _mote(tag == "Dust")
	parent.add_child(dust)
	return dust


static func _mote(fine: bool) -> QuadMesh:
	if _motes.has(fine):
		return _motes[fine]
	var mote := QuadMesh.new()
	mote.size = Vector2.ONE * (0.041 if fine else 0.073)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.vertex_color_use_as_albedo = true
	var soft_dot := GradientTexture2D.new()
	soft_dot.width = 32
	soft_dot.height = 32
	soft_dot.fill = GradientTexture2D.FILL_RADIAL
	soft_dot.fill_from = Vector2(0.5, 0.5)
	soft_dot.fill_to = Vector2(1, 0.5)
	soft_dot.gradient = Gradient.new()
	soft_dot.gradient.colors = PackedColorArray([Color.WHITE, Color(Color.WHITE, 0.0)])
	mat.albedo_texture = soft_dot
	mote.material = mat
	_motes[fine] = mote
	return mote


static func fireplace(parent: Node3D, point: Vector3) -> void:
	halo(parent, point, Vector2(4.1, 3.5), Color(AMBER, 0.53), 0.21)
	particles(parent, "Embers", point, Vector3(0.66, 0.12, 0.12), AMBER, 26, 1.38, 1.05)
	var light := OmniLight3D.new()
	light.name = "Firelight"
	light.position = point + Vector3.BACK * 0.42
	light.omni_range = 3.75
	light.light_color = Color("#ff8837")
	light.light_energy = 1.5
	parent.add_child(light)
	var flicker := light.create_tween().set_loops().set_trans(Tween.TRANS_SINE)
	for intensity: float in [1.22, 1.67, 1.42, 1.55, 1.09, 1.57]:
		flicker.tween_property(light, "light_energy", intensity, 0.15 + (intensity - 1) * 0.24)
