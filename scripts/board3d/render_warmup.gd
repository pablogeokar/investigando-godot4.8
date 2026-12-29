extends SubViewport

# A primeira utilização do piso, da chama e de Sprite3D pode compilar programas
# no driver. Desenhe uma única amostra durante a abertura, sem instanciar salas.
func _ready() -> void:
	size = Vector2i(64, 64)
	own_world_3d = true
	positional_shadow_atlas_size = 256
	msaa_3d = get_parent().get_viewport().msaa_3d
	render_target_update_mode = SubViewport.UPDATE_ONCE
	var camera := Camera3D.new()
	camera.position = Vector3(0, 2, 3)
	add_child(camera)
	camera.look_at(Vector3.ZERO)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.adjustment_enabled = true
	camera.environment = env
	var light := OmniLight3D.new()
	light.position = Vector3.UP * 2
	light.shadow_enabled = true
	add_child(light)
	# No GL a variante com luzes pontuais adicionais é diferente da de uma só luz.
	for i in range(4):
		var extra := OmniLight3D.new()
		extra.position = Vector3(i * 0.4, 1, 1)
		add_child(extra)
	var stage := Node3D.new()
	add_child(stage)
	_interior_samples(stage)
	ModelKit.surface(stage, Vector3(0, 0.1, 1.35), Vector2.ONE, RoomFurnishings.WATER)
	ModelKit.surface(stage, Vector3.ZERO, Vector2(4, 4), preload("res://assets/shaders/room_floor.gdshader"))
	ModelKit.surface(stage, Vector3(-0.8, 0.1, 0), Vector2.ONE, preload("res://assets/shaders/fire_flicker.gdshader"))
	ModelKit.surface(stage, Vector3(0.8, 0.1, 0), Vector2.ONE, preload("res://assets/shaders/water_caustics.gdshader"))
	var card := Sprite3D.new()
	card.texture = AssetRegistry.cards[&"srta_rosa"].texture
	card.pixel_size = 1.0 / card.texture.get_height()
	card.position.y = 0.6
	stage.add_child(card)
	var kit := ModelKit.new()
	kit.box(Vector3(0, 0.2, 1), Vector3.ONE * 0.4, Color.WHITE)
	kit.part(ModelKit.Shape.LAMP, Vector3(0.6, 0.2, 1.0), Vector3.ONE * 0.3, Color.WHITE)
	kit.build(stage)
	Atmosphere.particles(stage, "Dust", Vector3.UP, Vector3.ONE, Color.WHITE, 6, 1, 0.1)
	Atmosphere.halo(stage, Vector3.UP, Vector2.ONE, Color.WHITE)
	var label := ModelKit.label(stage, "A", Vector3.UP, 0.4)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	ModelKit.surface(stage, Vector3(0, 0.1, -1), Vector2.ONE, preload("res://assets/shaders/secret_portal.gdshader"))
	RenderingServer.frame_post_draw.connect(queue_free, CONNECT_ONE_SHOT)


func _interior_samples(stage: Node3D) -> void:
	# As superfícies do GLB usam cor por vértice, faces duplas e vidro com pré-passe.
	var lamp := StandardMaterial3D.new()
	lamp.cull_mode = BaseMaterial3D.CULL_DISABLED
	lamp.vertex_color_use_as_albedo = true
	lamp.emission_enabled = true
	var glass := StandardMaterial3D.new()
	glass.cull_mode = BaseMaterial3D.CULL_DISABLED
	glass.vertex_color_use_as_albedo = true
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
	var floor_finish := StandardMaterial3D.new()
	floor_finish.cull_mode = BaseMaterial3D.CULL_DISABLED
	floor_finish.albedo_texture = RoomFurnishings.GRAIN
	var samples: Array[Material] = [RoomFurnishings.varnish(), lamp, glass, floor_finish]
	for i: int in samples.size():
		var tile := MeshInstance3D.new()
		tile.mesh = ModelKit.mesh_for(ModelKit.Shape.BOX)
		tile.material_override = samples[i]
		tile.position = Vector3(i - 1, 0.65, -0.62)
		tile.scale = Vector3.ONE * 0.48
		stage.add_child(tile)
