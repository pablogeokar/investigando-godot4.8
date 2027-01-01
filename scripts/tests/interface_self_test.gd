extends Node

@onready var app: InvestigationApp = $App
var hud: GameHud
var failures := 0
var heard: Array[String] = []


func check(condition: bool, detail: String) -> void:
	if not condition:
		failures += 1
		push_error(detail)


func frames(count: int) -> void:
	for i in range(count):
		await get_tree().process_frame


func press(prefix: String) -> void:
	for button: Button in app.screen.find_children("*", "Button", true, false):
		if button.text.begins_with(prefix) and button.is_visible_in_tree() and not button.disabled:
			button.pressed.emit()
			return
	check(false, "Botão indisponível " + prefix)


func curtain(index: int) -> void:
	await frames(26)
	check(hud.locked and hud.viewer == -1 and not hud.hud.get_child_count() and
			not hud.drawer.get_child_count(), "Informação privada na troca.")
	check(hud.overlay.get_child(0) is PrivacyCurtain, "Faltou a cortina.")
	press("Sou " + hud.game.state.players[index].name)
	await frames(3)
	check(hud.viewer == index, "Destinatário da cortina.")


func check_notepad_columns(players: Array[PlayerState]) -> void:
	for owner: PlayerState in players:
		var panel := NotepadPanel.new()
		panel.draw_notes(owner, players, panel.queue_free)
		var grid := panel.find_children("*", "GridContainer", true, false)[0] as GridContainer
		check(grid.columns == players.size() + 1, "Uma coluna por jogador.")
		check(grid.get_child(0).text == "Carta" and grid.get_child(1).text == "Eu",
				"Colunas fixas do bloco.")
		var positions := {owner.index: 1}
		for seat: PlayerState in players:
			if seat.index == owner.index:
				continue
			var position := positions.size() + 1
			positions[seat.index] = position
			var header := grid.get_child(position)
			check(header.get_child(0).text == AssetRegistry.cards[seat.suspect_id].display_name,
					"Personagem no cabeçalho de " + seat.name)
			check(header.get_child_count() == (1 if seat.is_ai else 2),
					"Somente humanos têm uma segunda linha.")
			if not seat.is_ai:
				check(header.get_child(1).text == seat.name, "Nome do jogador sob o personagem.")
		for id: StringName in panel._rows:
			var row: Array = panel._rows[id]
			var start: int = row[0].get_index()
			check(start % grid.columns == 0, "Alinhamento das cartas no bloco.")
			for seat: PlayerState in players:
				var column: int = positions[seat.index]
				var cell: Button = row[2][seat.index]
				check(cell.get_index() == start + column, "Posição das marcas de " + seat.name)
				check(cell.text == NotepadPanel.SIGNS[owner.notepad.marks[id][seat.index]],
						"Marcas iniciais de " + seat.name)
		panel.free()


func dice() -> void:
	for i in range(6):
		var orientation := Basis(Quaternion(DiceTray3D.NORMALS[i], Vector3.UP))
		check(DiceTray3D.top_face(orientation) == i + 1, "Face superior.")
	check(DiceTray3D.top_face(Basis(Vector3.RIGHT, PI / 4)) == 0, "Quina inválida.")
	var tray := DiceTray3D.new()
	add_child(tray)
	var outcomes: Array = []
	var face_mesh: Mesh
	tray.settled.connect(func(values: Array[int]) -> void: outcomes.append(values))
	check(not tray.roll(3), "Quantidade inválida.")
	for i in range(8):
		var count := i % 2 + 1
		check(tray.roll(count) and not tray.roll(1), "Rolagem concorrente.")
		if not face_mesh:
			face_mesh = tray.bodies[0].get_child(1).mesh
		check(tray.bodies.back().get_child(1).mesh == face_mesh, "Malha duplicada na rolagem.")
		for frame in range(600):
			await get_tree().physics_frame
			if not tray.rolling:
				break
		check(not tray.rolling and outcomes.size() == i + 1, "Repouso e emissão única.")
		if tray.rolling:
			break
		check(outcomes[i].size() == count, "Quantidade de dados.")
		for j in range(count):
			var face := DiceTray3D.top_face(tray.bodies[j].basis)
			check(face > 0 and face == outcomes[i][j], "Valor diferente da face física.")
	# Online: o servidor decide o número; a bandeja reproduz uma rolagem gravada que para nele.
	check(DiceTray3D.library() != null and DiceTray3D.library().takes.size() >= 2, "Rolagens gravadas ausentes.")
	var wrong: Array[int] = [7]
	check(not tray.play(wrong), "Valor impossível.")
	for raw: Array in [[6, 6], [1, 4], [3], [2, 5], [4, 3], [6], [1, 1]]:
		var forced: Array[int] = []
		forced.assign(raw)
		outcomes.clear()
		check(tray.play(forced) and not tray.play(forced), "Reprodução concorrente.")
		# A face que vai parar em cima já precisa estar numerada no primeiro quadro.
		var first: Array = []
		for die: RigidBody3D in tray.bodies:
			first.append(die.get_children().filter(func(n: Node) -> bool: return n is MeshInstance3D).map(
					func(n: MeshInstance3D) -> Mesh: return n.mesh))
		for frame in range(900):
			await get_tree().process_frame
			if not tray.rolling:
				break
		check(outcomes.size() == 1 and outcomes[0] == forced, "Valores reproduzidos.")
		for j in range(forced.size()):
			var die := tray.bodies[j]
			var meshes: Array = die.get_children().filter(func(n: Node) -> bool: return n is MeshInstance3D).map(
					func(n: MeshInstance3D) -> Mesh: return n.mesh)
			check(meshes == first[j], "As faces mudaram durante a rolagem.")
			var shown := {}
			for surface: Node in die.get_children():
				if surface is MeshInstance3D:
					var normal: Vector3 = die.basis * surface.basis * Vector3.UP
					shown[snappedf(normal.y, 0.5)] = surface.mesh.material.get_shader_parameter("face")
			check(shown.get(1.0) == forced[j], "Face de cima não mostra o valor sorteado.")
			check(shown.get(1.0, 0) + shown.get(-1.0, 0) == 7, "Faces opostas devem somar 7.")
	tray.queue_free()


func _ready() -> void:
	# Apenas os comandos da suíte devem avançar a interface, inclusive com janela.
	get_viewport().gui_disable_input = true
	app.set_process_unhandled_input(false)
	AudioManager.cue_played.connect(func(id: String, _bus: String, _gain: float) -> void: heard.append(id))
	app.save_path = "user://interface_test_%d.res" % OS.get_process_id()
	app.settings.config.set_value("settings", "reduce", true)
	app.settings.apply(app.world)
	press("Toque para iniciar")
	check(app.screen.get_child(0) is IntroCutscene, "Introdução após a abertura.")
	var intro := app.screen.get_child(0) as IntroCutscene
	var music := intro.get_node("Som/Musica") as AudioStreamPlayer
	music.volume_linear = 1.0
	var position_before_skip := intro.elapsed
	press("Pular")
	await frames(12)
	check(intro.elapsed == position_before_skip and music.volume_linear > 0.0 and music.volume_linear < 1.0,
			"Pular deve congelar a animação e diminuir o volume gradualmente.")
	await frames(15)
	check(app.screen.get_child(0) is InvestigationMenu, "Pular introdução deve abrir o menu.")
	check(not AudioManager.intro_active, "Pular deve restaurar o áudio do menu.")
	await dice()
	check(not app.screen.get_child(0).can_continue, "Continuar sem partida.")
	press("Como jogar")
	for tab: String in ["Movimento", "Palpites", "Acusação", "O caso"]:
		press(tab)
	press("Voltar ao menu")
	press("Nova partida")
	var setup: MatchSetup = app.screen.get_child(0)
	setup.count.select(5)
	setup._refresh()
	setup._choose(7, 0)
	check(setup.configuration().players.size() == 8 and setup.configuration().validate(AssetRegistry.cards).is_empty(), "Oito assentos.")
	var full_game := GameController.new()
	var config := setup.configuration()
	config.players[0].name = "Maria Clara de Almeida"
	config.players[5].is_ai = false
	config.players[5].name = "Carlos"
	config.players[2].name = "Nome oculto da IA"
	check(full_game.start_match(config).is_empty(), "Partida mista de oito jogadores.")
	check_notepad_columns(full_game.state.players)
	full_game.free()
	setup.full.button_pressed = false
	check(setup.configuration().players.size() == 6 and setup.configuration().validate(AssetRegistry.cards).is_empty(), "Limite clássico.")
	setup.full.button_pressed = true
	setup.count.select(0)
	setup._refresh()
	for seat: Dictionary in setup.seats:
		seat.kind.select(0)
	setup.rules.rosa_starts.button_pressed = true
	press("Iniciar investigação")
	await frames(48)
	hud = app.screen.get_child(0)
	var first := hud.game.state.current_index
	await curtain(first)
	check_notepad_columns(hud.game.state.players)
	var hand := hud.game.state.active().hand.duplicate()
	press("Ver minhas cartas")
	var cards := hud.hud.find_children("*", "TextureButton", true, false)
	check(cards.size() == hand.size(), "Mão completa.")
	cards[0].pressed.emit()
	check(hud.locked, "Ampliação da carta.")
	press("Fechar")
	press("Bloco")
	var notes: NotepadPanel = hud.drawer.get_child(0)
	check(notes._rows.size() == 27, "Bloco completo.")
	var id: StringName = hud.game.state.envelope.weapon
	var other := (first + 1) % 3
	var previous: int = notes._notes.marks[id][other]
	notes._rows[id][2][other].pressed.emit()
	check(notes._notes.marks[id][other] != previous, "Marcação manual.")
	press("Fechar")
	var state := hud.game.state
	state.pawn_cells[state.active().suspect_id] = Vector2i(13, 5)
	app.world.board.sync(state)
	press("Jogar dados")
	check(hud.waiting and not hud.game.finish_roll([0, 7]) and not hud.game.roll_dice(), "Validação da rolagem.")
	for i in range(650):
		await frames(1)
		if not hud.waiting:
			break
	await frames(3)
	check("dice" in heard, "Som da colisão dos dados.")
	check(state.dice.size() == 2 and hud.highlights.visible, "Destaques.")
	for i in range(state.dice.size()):
		check(state.dice[i] == DiceTray3D.top_face(hud.tray.bodies[i].basis), "Motor e bandeja.")
	var routes := hud.game.movement_targets()
	var cell: Vector2i = routes.corridor_paths.keys()[0]
	var point := app.world.rig.camera.unproject_position(BoardLayout.grid_to_world(cell, 0))
	check(hud.highlights.pick(point) == cell and hud.highlights.hover(point) > 0, "Projeção e caminho.")
	var dots := hud.highlights.path.multimesh
	var count := dots.visible_instance_count
	check(count == 4 * routes.corridor_paths[cell].size() + 1, "Pontos da rota.")
	hud.highlights.preview(null)
	check(dots.visible_instance_count == 0, "Caminho residual.")
	hud.highlights.preview(cell)
	check(hud.highlights.path.multimesh == dots and dots.visible_instance_count == count,
			"Prévia recriou o MultiMesh.")
	press("Pausa")
	press("Salvar e voltar ao menu")
	await frames(3)
	press("Continuar")
	await frames(3)
	hud = app.screen.get_child(0)
	await curtain(first)
	state = hud.game.state
	check(state.active().hand == hand and hud.game.movement_targets() == routes and
			state.active().notepad.marks[id][other] != previous, "Restauração do turno, rotas, mão e bloco.")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(app.save_path))
	app.world.animation_speed = 10
	press("Entrar  ·  Jardim")
	await app.world.presentation_finished
	await frames(4)
	var modal: SuggestionModal = hud.overlay.get_child(0)
	check(modal.selected[2] == &"jardim_de_inverno", "Local travado.")
	# Com 16 cartas nas duas mãos há ao menos um suspeito ou arma.
	modal.selected[0] = state.envelope.suspect
	modal.selected[1] = state.envelope.weapon
	for index: int in [other, (other + 1) % 3]:
		for card: StringName in state.players[index].hand:
			for category in range(2):
				if card in modal._groups[category]:
					modal.selected[category] = card
	press("Confirmar palpite")
	await app.world.presentation_finished
	var owner := state.pending.refuter_index
	await curtain(owner)
	var choices := hud.overlay.find_children("*", "TextureButton", true, false)
	check(choices.size() == hud.game.matching_cards(owner).size(), "Somente provas válidas.")
	choices[0].pressed.emit()
	await curtain(first)
	check(hud.game.suggestion_for(0).shown_card_id == &"" and
			hud.game.suggestion_for(0, first).shown_card_id != &"", "Sigilo do histórico.")
	check(hud.overlay.find_children("*", "Sprite3D", true, false).size() == 1, "Prova 3D.")
	check("flip" in heard and "pencil" in heard, "Prova e anotação.")
	press("Registrar e fechar")
	await frames(3)
	press("Encerrar turno")
	if app.world.busy:
		await app.world.presentation_finished
	await curtain(other)
	press("Acusar!")
	modal = hud.overlay.get_child(0)
	var truth := state.envelope
	modal.selected.assign([truth.suspect, truth.weapon, truth.room])
	check(AudioManager.targets.tension > 0, "Trilha da acusação.")
	modal._shift(0, 1)
	press("Revisar acusação")
	check(not state.players[other].eliminated, "Eliminação prematura.")
	press("Acusar agora")
	if app.world.busy:
		await app.world.presentation_finished
	await frames(5)
	check(state.players[other].eliminated and hud.locked, "Aviso de eliminação.")
	press("Continuar")
	var last := (other + 1) % 3
	await curtain(last)
	press("Acusar!")
	modal = hud.overlay.get_child(0)
	modal.selected.assign([truth.suspect, truth.weapon, truth.room])
	press("Revisar acusação")
	check(state.phase != GameController.TurnPhase.GAME_OVER, "Dupla confirmação.")
	press("Acusar agora")
	await frames(100)
	check(hud._finished and state.winner_index == last, "Vitória.")
	check("stamp" in heard and "victory" in heard, "Eliminação e vitória.")
	press("Ver bloco final")
	press("Voltar")
	press("Menu")
	await frames(40)
	press("Nova partida")
	setup = app.screen.get_child(0)
	setup.count.select(0)
	setup._refresh()
	setup.seats[0].kind.select(1)
	setup.seats[1].kind.select(0)
	setup.rules.rosa_starts.button_pressed = true
	setup.dice.select(0)
	press("Iniciar investigação")
	await frames(48)
	hud = app.screen.get_child(0)
	app.world.animation_speed = 10
	check(hud.viewer == -1 and hud._is_ai(), "IA com dados privados na tela.")
	press("Pausa")
	await frames(80)
	check(hud.game.state.phase == GameController.TurnPhase.TURN_START, "IA avançou na pausa.")
	press("Retomar")
	var rolled := false
	for i in range(900):
		await frames(1)
		rolled = rolled or (hud.waiting and hud.tray.bodies.size() == 1)
		if hud.game.state.turn_number == 2 or hud.locked:
			break
	check(rolled, "IA precisa lançar um dado físico.")
	check(hud.game.state.turn_number == 2 or hud.game.state.pending != null, "IA não avançou.")
	AudioManager.stop()
	await frames(60)
	if failures == 0:
		print("Fase 5 aprovada. Jolt, interface, rotas, restauração, privacidade e revelação.")
	get_tree().quit(int(failures > 0))
