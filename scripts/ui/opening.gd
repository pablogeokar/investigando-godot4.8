extends Control

signal started
const U = preload("res://scripts/ui/case_ui.gd")
const GAME := "res://scenes/main/splash.tscn"
@export var loading := false

var _logo: TextureRect
var _tagline: Label
var _action: Button
var _progress: ProgressBar
var _status: Label
var _border := Control.new()
var _cards: Array[TextureRect] = []


func _ready() -> void:
	theme = U.THEME
	U.fill(self)
	if loading:
		U.sync_viewport_scale(get_window())
		get_window().size_changed.connect(_sync_scale)
	var background := AtlasTexture.new()
	background.atlas = preload("res://assets/images/tabuleiro_conceitual2.jpg")
	var bounds := background.atlas.get_size()
	background.region = Rect2(bounds * 0.09, bounds * 0.82)
	var map := U.picture(self, background, Vector2.ZERO)
	map.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	map.material = ShaderMaterial.new()
	map.material.shader = preload("res://assets/shaders/case_backdrop.gdshader")
	U.fill(map)
	_border.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_border)
	_border.draw.connect(_draw_trim)
	U.attach_corners(_border, 28, 3, U.BRASS_LIGHT)
	for id: StringName in [&"sala_de_musica", &"castical", &"srta_rosa"]:
		var card := U.picture(self, AssetRegistry.cards[id].texture, Vector2.ZERO)
		card.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		card.draw.connect(func() -> void:
			card.draw_rect(Rect2(Vector2(-2, -2), card.size + Vector2(4, 4)), U.BRASS_DARK, false, 2.0))
		_cards.append(card)
	var mark := AtlasTexture.new()
	mark.atlas = preload("res://assets/images/logo.png")
	mark.region = Rect2(0, 0, 1344, 599)
	_logo = U.picture(self, mark, Vector2.ZERO)
	_logo.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	_tagline = U.label(self, "Um crime. Oito suspeitos. Uma verdade.", 18, U.CREAM, true)
	_tagline.clip_text = true
	_tagline.add_theme_color_override("font_shadow_color", Color.BLACK)
	_status = U.label(self, "Preparando a investigação…", 15, U.BRASS_LIGHT)
	_progress = ProgressBar.new()
	_progress.max_value = 1.0
	_progress.show_percentage = false
	_progress.add_theme_stylebox_override("background", U.style_box(U.WALNUT_DARK, U.BRASS_DARK, 1, 4, Color.TRANSPARENT, 0, 0, 0))
	_progress.add_theme_stylebox_override("fill", U.style_box(U.BRASS_LIGHT, U.GOLD, 0, 4, Color.TRANSPARENT, 0, 0, 0))
	add_child(_progress)
	_action = U.button(self, "Toque para iniciar", started.emit, U.GOLD, U.sprite("icon_magnifier"), 26)
	_action.add_theme_font_size_override("font_size", 18)
	_action.visible = not loading
	_status.visible = loading
	_progress.visible = loading
	resized.connect(_layout)
	_layout()
	if loading:
		_load_game()


func _sync_scale() -> void:
	U.sync_viewport_scale(get_window())


func present() -> void:
	_action.modulate.a = 0.0
	_action.pivot_offset = _action.size * 0.5
	_action.scale = Vector2.ONE * 0.92
	var arrive := create_tween().set_parallel().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	arrive.tween_property(_action, "modulate:a", 1.0, 0.32)
	arrive.tween_property(_action, "scale", Vector2.ONE, 0.4)


func _layout() -> void:
	var area := U.safe_rect(self)
	_border.position = area.position
	_border.size = area.size
	_border.queue_redraw()
	var center := area.size * 0.5
	var portrait := area.size.x < area.size.y * 0.93
	var short := area.size.y < 510
	var logo_w := minf(area.size.x * (1.05 if portrait else 0.84), minf(900, area.size.y * (1.24 if short else 1.09)))
	var y := area.size.y * (0.51 if portrait else (0.365 if short else 0.395))
	_logo.size = Vector2(logo_w, logo_w * 599.0 / 1344.0)
	_logo.position = area.position + Vector2(center.x, y) - _logo.size / 2.0
	var tagline_size := clampi(int(logo_w * 0.036), 13, 22)
	var font := _tagline.get_theme_font("font")
	while tagline_size > 10 and font.get_string_size(_tagline.text, HORIZONTAL_ALIGNMENT_LEFT, -1, tagline_size).x > area.size.x - 36:
		tagline_size -= 1
	_tagline.add_theme_font_size_override("font_size", tagline_size)
	_tagline.size = Vector2(area.size.x - 32, tagline_size * 2.7)
	_tagline.position = area.position + Vector2(16, y + _logo.size.y * 0.5 - tagline_size * 0.66)
	var card_w := minf(area.size.x * 0.26, area.size.y * 0.16)
	for i in 3:
		var card := _cards[i]
		card.visible = portrait or (not short and area.size.x > 960)
		card.size = Vector2(card_w, card_w * 4.0 / 3.0)
		card.pivot_offset = card.size * 0.5
		var side: float = [-1.0, 1.0, 0.0][i]
		card.modulate = Color.WHITE
		if portrait:
			card.position = area.position + Vector2(center.x + side * card_w * 0.88, area.size.y * 0.208 + absf(side) * card_w * 0.16) - card.pivot_offset
			card.rotation = side * 0.26
		else:
			card.visible = card.visible and i != 2
			card.modulate = Color(0.82, 0.8, 0.75, 0.84)
			card.position = area.position + Vector2(center.x + side * (center.x - card_w * 0.78), area.size.y * 0.75) - card.pivot_offset
			card.rotation = side * 0.21
	var action_y := area.size.y * (0.813 if portrait else 0.825)
	var w := minf(area.size.x - 58, 292.0)
	_action.size = Vector2(w, 48 if short else 58)
	_action.position = area.position + Vector2(center.x, action_y) - _action.size / 2
	_progress.size = Vector2(w, 7)
	_progress.position = area.position + Vector2(center.x - w / 2, action_y + 13)
	_status.size = Vector2(area.size.x, 26)
	_status.position = area.position + Vector2(0, action_y - 24)


func _draw_trim() -> void:
	var rect := Rect2(Vector2.ZERO, _border.size)
	_border.draw_rect(rect.grow(-1), Color(U.BRASS, 0.85), false, 2)
	_border.draw_rect(rect.grow(-7), Color(U.BRASS, 0.46), false, 1)
	for y: float in [7.0, rect.size.y - 7.0]:
		var point := Vector2(rect.size.x / 2, y)
		_border.draw_circle(point, 4, U.BRASS)
		_border.draw_circle(point, 2, U.WALNUT)


func _load_game() -> void:
	# Os modelos são compartilhados com as cenas. Mantenha-os no cache até a
	# montagem do tabuleiro, sem inicializar scripts do jogo em outra thread.
	var paths: PackedStringArray = []
	for room: StringName in AssetRegistry.board.rooms:
		paths.append("res://assets/models/mansion/%s.glb" % room)
	for suspect: StringName in AssetRegistry.board.spawns:
		paths.append("res://scenes/characters/%s.tscn" % suspect)
	var models: Array[PackedScene] = []
	_progress.max_value = paths.size()
	await get_tree().process_frame
	for path in paths:
		_status.text = "Preparando a mansão…" if models.size() < AssetRegistry.board.rooms.size() else "Reunindo os suspeitos…"
		if ResourceLoader.load_threaded_request(path, "PackedScene") != OK:
			break
		while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			await get_tree().process_frame
		var model := ResourceLoader.load_threaded_get(path) as PackedScene
		if not model:
			break
		models.append(model)
		_progress.value = models.size()
		await get_tree().process_frame
	if models.size() == paths.size():
		_status.text = "Montando o tabuleiro…"
		await get_tree().process_frame
		var tree := get_tree()
		if tree.change_scene_to_file(GAME) == OK:
			tree.scene_changed.connect(func() -> void: models.clear(), CONNECT_ONE_SHOT)
			return
	_status.text = "Falha ao carregar a partida."
	_progress.hide()
	_action.text = "Tentar novamente"
	_action.show()
	_action.position.y += 24
	await _action.pressed
	get_tree().reload_current_scene()
