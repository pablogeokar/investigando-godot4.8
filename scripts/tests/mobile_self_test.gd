extends Node

const SIZES := [Vector2i(375, 665), Vector2i(844, 390), Vector2i(390, 844),
		Vector2i(768, 1024), Vector2i(1024, 768), Vector2i(1440, 900)]
var viewport := SubViewport.new()
var app: InvestigationApp
var failures := 0


func check(condition: bool, what: String) -> void:
	if not condition:
		failures += 1
		push_error("%s · %s" % [viewport.size, what])


func _layout() -> void:
	for i in 8:
		await get_tree().process_frame


func _check_bounds(stage: String) -> void:
	var area := Rect2(Vector2.ZERO, Vector2(viewport.size)).grow(1)
	for c: Control in app.screen.find_children("*", "Control", true, false):
		if not c.is_visible_in_tree():
			continue
		var rect := c.get_global_rect()
		if c is PanelContainer and c.get_parent() is ColorRect:
			check(area.encloses(rect), stage + " · moldura fora da tela " + str(rect))
		if c is Label and c.autowrap_mode != TextServer.AUTOWRAP_OFF and c.text.length() > 10:
			check(rect.size.x > 52, stage + " · texto sem largura " + c.text)
		if c is BaseButton and not _scrollable(c):
			check(area.encloses(rect), stage + " · botão fora da tela " + str(c.get_path()) + str(rect))


func _scrollable(c: Control) -> bool:
	var parent := c.get_parent()
	while parent != app.screen:
		if parent is ScrollContainer:
			return true
		parent = parent.get_parent()
	return false


func _rotate(stage: String) -> void:
	for size: Vector2i in SIZES:
		viewport.size = size
		await _layout()
		_check_bounds(stage)


func _type_in(field: LineEdit, value: String) -> void:
	await _layout()
	viewport.gui_disable_input = false
	field.grab_focus()
	field.edit()
	for letter in value:
		var key := InputEventKey.new()
		key.unicode = letter.unicode_at(0)
		key.pressed = true
		viewport.push_input(key, true)
	viewport.gui_disable_input = true


func _check_intro_audio(intro: IntroCutscene) -> void:
	var sequence := intro.cutscene_player.get_animation(IntroCutscene.SEQUENCE)
	var buses := {"Musica": &"Music", "Chuva": &"Ambience", "Passos": &"SFX",
			"Portoes": &"SFX", "Arrasto": &"SFX", "Queda": &"SFX", "Folego": &"SFX"}
	var cues := {"Musica": [0.0], "Chuva": [0.0], "Passos": [0.0, 10.0, 21.4],
			"Portoes": [0.2, 16.33, 25.54], "Arrasto": [10.0], "Queda": [15.79], "Folego": [0.0]}
	check(AudioManager.intro_active, "A música do menu deve ceder lugar à da introdução.")
	for id: String in buses:
		var path := NodePath("Som/" + id)
		var track := sequence.find_track(path, Animation.TYPE_AUDIO)
		var channel := intro.get_node_or_null(path) as AudioStreamPlayer
		check(channel != null and channel.bus == buses[id], "Canal de áudio de " + id)
		if track < 0 or sequence.track_get_key_count(track) != cues[id].size():
			check(false, "Faltam sons na trilha " + id)
			continue
		check(sequence.track_is_enabled(track), "Trilha desativada " + id)
		for key in sequence.track_get_key_count(track):
			var time := sequence.track_get_key_time(track, key)
			var clip := sequence.audio_track_get_key_stream(track, key) as AudioStreamOggVorbis
			check(is_equal_approx(time, cues[id][key]), "Som fora de sincronia em " + id)
			check(clip != null and not clip.loop and time + clip.get_length() <= sequence.length + 0.01,
					"Clipe inválido em " + id)
			if clip and id in ["Musica", "Chuva"]:
				check(absf(clip.get_length() - sequence.length) < 0.01, "Duração de " + id)
			if clip and id == "Folego":
				check(absf(clip.get_length() - IntroCutscene.CUTS[0]) < 0.01, "Respiração após o corte.")


func _check_rico(intro: IntroCutscene) -> void:
	var actor := intro._cast._rico
	var mesh := actor.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var eyes := mesh.find_blend_shape_by_name("Olhos_fechados")
	var breath := mesh.find_blend_shape_by_name("Folego")
	var fear := mesh.find_blend_shape_by_name("Pavor")
	if mini(eyes, mini(breath, fear)) < 0:
		check(false, "O rosto do Sr. Rico perdeu as expressões na exportação.")
		return
	for t: float in [4.0, 9.999, 10.0, 14.8, 16.5, 21.0, 31.5, 4.0]:
		intro.cutscene_player.seek(t, true)
		if t < 10:
			check(mesh.get_blend_shape_value(eyes) < 0.01 and mesh.get_blend_shape_value(fear) > 0.9,
					"Expressão do Sr. Rico na perseguição em %s s." % t)
		else:
			check(mesh.get_blend_shape_value(eyes) > 0.99 and mesh.get_blend_shape_value(breath) < 0.01
					and mesh.get_blend_shape_value(fear) < 0.01, "Rosto inerte no arrasto e no cerco em %s s." % t)


func _intro() -> void:
	var accept := InputEventKey.new()
	accept.keycode = KEY_SPACE
	accept.pressed = true
	viewport.gui_disable_input = false
	viewport.push_input(accept, true)
	accept.echo = true
	viewport.push_input(accept, true)
	viewport.gui_disable_input = true
	await _layout()
	var intro := app.screen.get_child(0) as IntroCutscene
	if not intro:
		check(false, "A tecla de início deve abrir a introdução uma só vez.")
		app.menu()
		return
	var player := intro.cutscene_player
	_check_intro_audio(intro)
	_check_rico(intro)
	check(player.is_playing() and player.current_animation_length == 40, "Duração da introdução.")
	check(intro._cast._clips.size() == 10 and intro._cast._right != null, "Elenco e garagem importados.")
	check(viewport.disable_3d and intro._view.own_world_3d, "Isolamento do tabuleiro.")
	for i in 4:
		player.seek([0.0, 10.0, 21.0, 32.0][i], true)
		check(intro._view.get_camera_3d() == intro.cameras[i], "Corte de câmera %d." % (i + 1))
		check(intro._cast._killer.visible == (i < 2) and intro._cast._suspects[0].visible == (i >= 2),
				"Elenco no corte %d." % (i + 1))
	for cue: float in intro._overlay.CUES:
		var line := intro._overlay._lines[cue]
		player.seek(cue - 0.1, true)
		check(line.modulate.a == 0, "Texto antecipado na placa.")
		player.seek(cue + 0.6, true)
		check(line.modulate.a == 1, "Texto ausente na placa.")
	player.pause()
	for size: Vector2i in SIZES:
		viewport.size = size
		await _layout()
		_check_bounds("introdução")
		var plate := intro._overlay._plate
		var bounds := Rect2(plate.global_position, plate.size * plate.scale)
		check(Rect2(Vector2.ZERO, Vector2(size)).grow(1).encloses(bounds), "Placa fora da tela.")
		check(not bounds.intersects(intro._overlay._skip.get_global_rect()), "Pular sobre a placa.")
	player.play()
	player.seek(39.9, true)
	await _layout()
	await _layout()
	check(app.screen.get_child_count() == 1 and app.screen.get_child(0) is InvestigationMenu
			and not viewport.disable_3d, "Fim da introdução deve restaurar o tabuleiro e abrir o menu.")
	check(not AudioManager.intro_active, "O áudio do menu deve voltar ao terminar a cena.")


func _ready() -> void:
	viewport.size = SIZES[0]
	viewport.own_world_3d = true
	viewport.gui_disable_input = true
	add_child(viewport)
	app = preload("res://scenes/main/splash.tscn").instantiate()
	viewport.add_child(app)
	app.settings.config.set_value("settings", "reduce", true)
	app.settings.apply(app.world)
	await _rotate("abertura")
	await _intro()
	await _rotate("menu")
	var menu: InvestigationMenu = app.screen.get_child(0)
	menu._help(2)
	await _rotate("ajuda")
	app.open_lobby()
	var lobby: LobbyScreen = app.screen.get_child(0)
	await _type_in(lobby._url, "ws://127.0.0.1:18582/ws")
	await _type_in(lobby._name, "João Luís")
	await _rotate("conexão")
	check(lobby._url.text == "ws://127.0.0.1:18582/ws", "Substituição do endereço do servidor.")
	check(lobby._name.text == "João Luís", "Nome perdido na conexão.")
	lobby._show_rooms()
	await _type_in(lobby._join_code, "K7P2Q123456")
	await _rotate("salas")
	check(lobby._join_code.text == "K7P2Q123", "Limite e preservação do código após girar.")
	app.setup()
	var setup: MatchSetup = app.screen.get_child(0)
	setup.count.select(5)
	setup._refresh()
	await _type_in(setup.seats[0].field, "Maria Clara de Almeida!")
	setup.rules.rosa_starts.button_pressed = true
	await _rotate("participantes")
	check(setup.configuration().players.size() == 8 and setup.configuration().rosa_starts
			and setup.seats[0].field.text == "Maria Clara de Almeida", "Formulário perdido após girar.")
	var config := setup.configuration()
	config.seed_value = 7
	await app.start_match(config)
	var hud: GameHud = app.screen.get_child(0)
	await _rotate("HUD")
	hud._pause()
	await _rotate("pausa")
	hud._preferences()
	await _rotate("configurações")
	hud._dismiss()
	hud._history()
	await _rotate("histórico")
	hud._close_drawer()
	hud._open_notes(hud.game.state.active())
	var notes: NotepadPanel = hud.drawer.get_child(0)
	notes.highlight_open.button_pressed = true
	await _rotate("bloco")
	notes = hud.drawer.get_child(0)
	check(notes.highlight_open.button_pressed, "Destaques do bloco perdidos após girar.")
	hud._close_drawer()
	hud._zoom(hud.game.state.active().hand[0])
	await _rotate("carta")
	hud._dismiss()
	var curtain := PrivacyCurtain.new()
	hud.overlay.add_child(curtain)
	curtain.cover(hud.game.state.active(), hud._dismiss)
	await _rotate("privacidade")
	hud._dismiss()
	hud._guess(true)
	var modal: SuggestionModal = hud.overlay.get_child(0)
	modal._shift(0, 1)
	var selection := modal.selected.duplicate()
	await _rotate("acusação")
	modal._confirm()
	await _rotate("revisão")
	check(selection == modal.selected, "Seleção alterada após girar.")
	hud._dismiss()
	hud._dialog()
	var reveal := RefutationModal.new()
	hud.overlay.add_child(reveal)
	var record := SuggestionRecord.new()
	record.shown_card_id = &"corda"
	record.suspect_id = &"srta_rosa"
	record.weapon_id = &"corda"
	record.room_id = &"cozinha"
	var choices: Array[StringName] = [record.suspect_id, record.weapon_id, record.room_id]
	reveal.choose(record, choices, func(_id: StringName) -> void: pass)
	await _rotate("contestação")
	CaseUI.clear(reveal)
	reveal.reveal(record, "Maria Clara de Almeida", hud._dismiss)
	await _rotate("prova")
	hud._dismiss()
	hud._execute(hud.game.roll_dice)
	await _layout()
	viewport.size = SIZES[0]
	await _layout()
	var cell: Vector2i = hud.game.movement_targets().corridor_paths.keys()[0]
	var point := app.world.rig.camera.unproject_position(BoardLayout.grid_to_world(cell))
	var event := InputEventScreenTouch.new()
	event.index = 31
	event.position = point
	event.pressed = true
	hud._unhandled_input(event)
	check(hud._pending_move == null, "Movimento antes de soltar o dedo.")
	event.pressed = false
	event.position += Vector2(30, 0)
	hud._unhandled_input(event)
	check(hud._pending_move == null, "Arrastar não deve selecionar.")
	event.position = point
	event.pressed = true
	hud._unhandled_input(event)
	event.pressed = false
	hud._unhandled_input(event)
	check(hud._pending_move == cell, "Prévia da casa tocada.")
	await _rotate("destino")
	await _room_exit(hud)
	await _solo_refutation(hud)
	AudioManager.stop()
	await _layout()
	if failures == 0:
		print("Interface móvel aprovada em %d tamanhos." % SIZES.size())
	get_tree().quit(0 if failures == 0 else 1)


func _room_exit(hud: GameHud) -> void:
	viewport.size = Vector2i(390, 670)
	await _layout()
	var world := hud.world
	var game := hud.game
	var saved := game.snapshot()
	var actor := saved.active().suspect_id
	saved.place_in_room(actor, &"salao_de_festas")
	saved.dice.assign([3, 2])
	hud._pending_move = null
	world.resume_match(saved)
	hud._refresh = true
	await _layout()
	var pawn := world.board.pawns[actor]
	check(pawn.is_visible_in_tree() and pawn.ring.visible, "Peão oculto na saída da sala.")
	var finger := 30
	viewport.gui_disable_input = false
	for door: RoomData.Door in AssetRegistry.board.rooms[&"salao_de_festas"].doors:
		var point := world.rig.camera.unproject_position(BoardLayout.grid_to_world(door.outside))
		finger += 1
		for pressed in [true, false]:
			var event := InputEventScreenTouch.new()
			event.index = finger
			event.position = point
			event.pressed = pressed
			viewport.push_input(event, true)
		await _layout()
		check(hud._pending_move == door.outside, "Toque ignorado na saída " + str(door.outside))
		check(BoardLayout.world_to_grid(pawn.position) == door.cell, "Peão na porta errada.")
		check(game.state.room() == &"salao_de_festas" and not game.state.pawn_cells.has(actor),
				"A prévia alterou a posição da partida.")
	viewport.gui_disable_input = true


func _solo_refutation(hud: GameHud) -> void:
	var game := hud.game
	var state := game.state
	var person := state.current_index
	check(not hud._shared and not state.active().is_ai, "Esperava uma pessoa contra a IA.")
	# A IA imediatamente anterior faz um palpite que a pessoa pode contestar.
	state.current_index = (person + state.players.size() - 1) % state.players.size()
	_make_guess(hud, person)
	await _layout()
	var cards := hud.overlay.find_children("*", "TextureButton", true, false)
	check(hud.locked and hud.viewer == person and not cards.is_empty(), "Contestação solo não abriu diretamente.")
	if cards.is_empty():
		return
	cards[0].pressed.emit()
	await _layout()
	check(not hud.locked and state.pending == null and hud._is_ai(), "IA não retomou após a contestação.")
	# Agora a pessoa recebe uma carta da IA sem precisar passar o aparelho.
	state.current_index = person
	_make_guess(hud, (person + 1) % state.players.size())
	await _layout()
	check(hud._is_ai(), "Esperava que a IA contestasse o palpite.")
	hud._execute(game.step_ai)
	await _layout()
	check(hud.locked and hud.viewer == person and hud.overlay.find_children("*", "Sprite3D", true, false).size() == 1,
			"A prova da IA não foi revelada diretamente.")
	for button: Button in hud.overlay.find_children("*", "Button", true, false):
		if button.text.begins_with("Registrar"):
			button.pressed.emit()
	await _layout()
	check(not hud.locked and state.phase == GameController.TurnPhase.ACCUSATION_PHASE, "Turno travado após registrar prova.")


func _make_guess(hud: GameHud, responder: int) -> void:
	var state := hud.game.state
	var ids: Array[StringName] = [&"madame_violeta", &"cachimbo", &"area_da_piscina"]
	var card := state.players[responder].hand[0]
	ids[AssetRegistry.cards[card].category] = card
	state.place_in_room(state.active().suspect_id, ids[2])
	state.phase = GameController.TurnPhase.SUGGESTION_PHASE
	hud._execute(hud.game.suggest.bind(ids[0], ids[1]))
	check(state.pending != null and state.pending.refuter_index == responder, "Destinatário da contestação.")
