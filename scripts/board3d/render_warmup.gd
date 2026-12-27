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
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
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
	add_child(DirectionalLight3D.new())
	var stage := Node3D.new()
	add_child(stage)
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
