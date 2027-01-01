extends Node3D

# Os GLBs usam o mesmo espaço em metros. A translação das mãos e a do corpo
# já estão sincronizadas no Blender, inclusive na soltura e na queda.
const MODELS := "res://assets/models/intro/"
const SUSPECTS := [&"Madame_Violeta", &"Delegado_Moura", &"Dra_Verde", &"Sr_Marinho",
		&"Coronel_Brandao", &"Dona_Branca", &"Professor_Lima", &"Srta_Rosa"]
const BODY := Vector3(0.68, 0, -8.45)
const CONTACT := preload("res://assets/shaders/room_contact.gdshader")
const SCUFF := preload("res://assets/shaders/intro_scuff.gdshader")

var _clips: Dictionary[Node3D, AnimationPlayer] = {}
var _shadows: Dictionary[Node3D, MeshInstance3D] = {}
var _rico: Node3D
var _killer: Node3D
var _suspects: Array[Node3D] = []
var _skeleton: Skeleton3D
var _heels: Dictionary[int, MeshInstance3D] = {}
var _scuff: ShaderMaterial
var _right: Node3D
var _left: Node3D


func _ready() -> void:
	var garage := _model(&"Garagem_Mansao")
	if garage:
		_right = garage.find_child("Portao_D", true, false)
		_left = garage.find_child("Portao_E", true, false)
		ModelKit.surface(garage, Vector3(-1.98, 0.008, -8.1), Vector2(3.5, 7.4), CONTACT)
	else:
		_placeholder_garage()
	_rico = _actor(&"Sr_Rico", &"perseguicao_arrasto", Color("#4A3525"))
	_skeleton = _rico.find_child("Skeleton3D", true, false)
	if _skeleton:
		var marks := ModelKit.surface(self, Vector3(0.14, 0.003, -5.7), Vector2(1.36, 4.45), SCUFF)
		_scuff = marks.mesh.surface_get_material(0)
		for ankle: StringName in [&"ankle0", &"ankle1"]:
			var bone := _skeleton.find_bone(ankle)
			if bone >= 0:
				_heels[bone] = ModelKit.surface(_rico, Vector3.ZERO, Vector2(0.34, 0.46), CONTACT)
	_killer = _actor(&"Assassino_Anonimo", &"perseguicao_arrasto", Color("#6B1D26"))
	_cloak()
	for id: StringName in SUSPECTS:
		_suspects.append(_actor(id, &"cerco", Color("#C5A059")))


func _model(id: StringName) -> Node3D:
	var path := MODELS + String(id).to_lower() + ".glb"
	if not ResourceLoader.exists(path):
		return null
	var packed := load(path) as PackedScene
	if not packed:
		return null
	var model := packed.instantiate() as Node3D
	model.name = id
	add_child(model)
	return model


func _actor(id: StringName, clip: StringName, tint: Color) -> Node3D:
	var model := _model(id)
	if model:
		var players := model.find_children("*", "AnimationPlayer", true, false)
		for player: AnimationPlayer in players:
			if player.has_animation(clip):
				# O mestre é o único relógio. Uma pausa ou um salto afeta todos os ossos.
				player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
				player.play(clip)
				_clips[model] = player
				_shadows[model] = ModelKit.surface(model, Vector3.ZERO, Vector2(1.05, 0.88), CONTACT)
				return model
		model.free()
	var stand_in := Node3D.new()
	stand_in.name = id
	add_child(stand_in)
	var figure := MeshInstance3D.new()
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.22
	capsule.height = 1.7
	capsule.material = StandardMaterial3D.new()
	capsule.material.albedo_color = tint
	figure.mesh = capsule
	figure.position.y = 0.85
	stand_in.add_child(figure)
	var label := Label3D.new()
	label.text = String(id).replace("_", " ")
	label.position.y = 1.86
	label.pixel_size = 0.002
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	stand_in.add_child(label)
	return stand_in


func _cloak() -> void:
	# A lã do original é marrom. Preserve o relevo e a trama, tingindo só a capa.
	for mesh: MeshInstance3D in _killer.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var mat := mesh.get_active_material(i) as StandardMaterial3D
			if mat and mat.resource_name == "assassino_lã":
				var velvet := mat.duplicate() as StandardMaterial3D
				velvet.vertex_color_use_as_albedo = false
				velvet.albedo_color = Color("#6B1D26")
				velvet.normal_scale = 0.42
				mesh.set_surface_override_material(i, velvet)


func _placeholder_garage() -> void:
	var kit := ModelKit.new()
	kit.box(Vector3(0, -0.05, -20), Vector3(16, 0.1, 44), Color("#675E56"))
	for sign_x: float in [-1.0, 1.0]:
		kit.box(Vector3(sign_x * 3.15, 1.9, -12.66), Vector3(2.3, 3.8, 0.18), Color("#4A3525"))
	kit.build(self)


func open_doors(angle: float) -> void:
	if _right and _left:
		_right.rotation.y = deg_to_rad(angle)
		_left.rotation.y = deg_to_rad(-angle)


func rico_on_floor() -> Vector3:
	var root := _rico.get_child(0) as Node3D if _clips.has(_rico) else _rico
	return Vector3(root.position.x, 0, root.position.z)


func pose(seconds: float) -> void:
	# Não interpole as posições em lados opostos do corte entre os quadros 300 e 301.
	var t := minf(seconds, 299.0 / 30.0) if seconds < 10.0 else seconds
	_killer.visible = seconds < 21.0
	for actor: Node3D in [_rico, _killer]:
		if not actor.visible:
			continue
		if _clips.has(actor):
			# As passadas e a aproximação foram animadas em um único relógio no Blender.
			_sample(actor, t)
		else:
			_placeholder_pose(actor, t)
	for i in _suspects.size():
		var actor := _suspects[i]
		actor.visible = seconds >= 21.0
		if not actor.visible:
			continue
		if _clips.has(actor):
			_sample(actor, seconds - 21.0)
		else:
			var angle := lerpf(-1.6, 1.6, i / 7.0)
			actor.position = BODY + Vector3(1.55 * sin(angle), 0, -2.6 * cos(angle))


func _sample(actor: Node3D, t: float) -> void:
	var player := _clips[actor]
	var local := minf(t, player.current_animation_length)
	if is_equal_approx(local, player.current_animation_position) and local > 0.0:
		return
	player.seek(local, true, true)
	var rig := actor.get_child(0) as Node3D
	var shadow := _shadows[actor]
	if rig:
		shadow.position = Vector3(rig.position.x, 0.009, rig.position.z)
	if actor == _rico:
		shadow.scale.z = 1.0 if t < 10 else 2.2 + 0.95 * smoothstep(15.8, 16.8, t)
		shadow.rotation.y = -0.22 if t >= 10 else 0.0
		if _scuff:
			_scuff.set_shader_parameter("edge", -rig.position.z - 4.42 if t >= 10 else 0.0)
		# No arrasto os calcanhares são os únicos apoios até o quadril cair.
		for bone: int in _heels:
			var heel := _heels[bone]
			heel.visible = t >= 10
			if heel.visible:
				var joint := _skeleton.to_global(_skeleton.get_bone_global_pose(bone).origin)
				heel.global_position = Vector3(joint.x, 0.008, joint.z)


func _placeholder_pose(actor: Node3D, t: float) -> void:
	actor.rotation = Vector3.ZERO
	if t < 10.0:
		var origin := Vector3(0.51, 0, -10.44) if actor == _rico else Vector3(-0.49, 0, -6.42)
		actor.position = origin + Vector3.FORWARD * 2.5 * t
		return
	var pos := Vector3(0, 0, -4.42).lerp(BODY, smoothstep(10, 16, t))
	if actor == _rico:
		actor.position = pos + Vector3(0, 0.22, 0.85)
		actor.rotation.x = lerpf(-1.2, -PI / 2, smoothstep(16, 17, t))
	else:
		actor.position = pos + Vector3.FORWARD * (1.1 + smoothstep(18, 21, t) * 10)

