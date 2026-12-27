extends Node

const Phase = GameController.TurnPhase
const IDS: Array[StringName] = [&"srta_rosa", &"dona_branca", &"dra_verde", &"professor_lima",
		&"coronel_brandao", &"sr_marinho", &"delegado_moura", &"madame_violeta"]

var failures: int = 0
var game: GameController = GameController.new()


func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)


func config(count: int, seed_value: int = 1, bots: bool = false) -> MatchConfig:
	var setup: MatchConfig = MatchConfig.new()
	setup.seed_value = seed_value
	setup.rosa_starts = not bots
	for i: int in range(count):
		var player: PlayerSetup = PlayerSetup.new()
		player.suspect_id = IDS[i]
		player.name = str(i)
		player.is_ai = bots
		player.ai_difficulty = (seed_value + i) % 3 as PlayerSetup.Difficulty
		setup.players.append(player)
	return setup


func start(setup: MatchConfig) -> MatchState:
	game.free()
	game = GameController.new()
	check(game.start_match(setup).is_empty(), "Falha na preparação.")
	return game.state


func _ready() -> void:
	get_tree().quit(1)
	check(test_deals(), "Distribuição interrompida.")
	check(test_order(), "Ordem interrompida.")
	check(test_paths(), "Validação do grafo interrompida.")
	check(test_turns(), "Validação de turnos interrompida.")
	check(test_refutation(), "Contestação interrompida.")
	check(test_notes(), "Dedução interrompida.")
	check(test_restore(), "Restauração interrompida.")
	check(simulate(), "Simulações interrompidas.")
	game.free()
	if failures == 0:
		print("Fase 2 aprovada.")
		get_tree().quit(0)


func simulate() -> bool:
	var turns: int = 0
	var longest: int = 0
	var matches: int = 200 if "--extended" in OS.get_cmdline_user_args() else 50
	for n: int in range(1, matches + 1):
		var setup: MatchConfig = config(3 + n % 6, n, true)
		if n > 50:
			for player: PlayerSetup in setup.players:
				player.ai_difficulty = floori((n - 51) / 50.0) as PlayerSetup.Difficulty
		setup.dice_count = 1 + n % 2
		setup.require_hall_for_accusation = n % 4 == 0
		setup.use_eight_suspects = setup.players.size() > 6 or n % 3 != 0
		var state: MatchState = start(setup)
		for step: int in range(3000):
			if state.phase == Phase.GAME_OVER:
				break
			if not game.step_ai():
				push_error("Comando inválido na semente %d, fase %d." % [n, state.phase])
				return false
		check(state.phase == Phase.GAME_OVER, "Limite atingido na semente %d." % n)
		for player: PlayerState in state.players:
			for category: int in player.notepad.solution:
				check(player.notepad.solution[category] in state.envelope.values(), "Dedução falsa %d." % n)
		turns += state.turn_number
		longest = maxi(longest, state.turn_number)
	print("%d partidas, %d turnos, máximo de %d por partida." % [matches, turns, longest])
	return true


func test_deals() -> bool:
	for full: bool in [true, false]:
		for count: int in range(3, 9 if full else 7):
			var setup: MatchConfig = config(count, count)
			setup.use_eight_suspects = full
			var state: MatchState = start(setup)
			var seen: Array = state.envelope.values()
			check(seen.size() == 3 and GameRules.is_valid(AssetRegistry.cards, state.envelope, full), "Envelope.")
			var sizes: Array[int] = []
			for player: PlayerState in state.players:
				sizes.append(player.hand.size())
				for id: StringName in player.hand:
					check(id not in seen and (full or AssetRegistry.cards[id].classic_six), "Carta repetida ou excluída.")
					seen.append(id)
			check(seen.size() == (27 if full else 25), "Total de cartas.")
			check(sizes.max() - sizes.min() <= 1, "Distribuição desigual.")
			check(state.pawn_cells.size() == (8 if full else 6), "Peões iniciais.")
			var rooms: Array = []
			for room: StringName in state.weapons.values():
				check(room not in rooms and AssetRegistry.board.rooms.has(room), "Armas sobrepostas.")
				rooms.append(room)
			check(rooms.size() == 8, "Total de armas.")
			check(state.current_index == 0, "A Srta. Rosa deveria começar.")
			var replay: MatchState = start(setup)
			check(replay.envelope == state.envelope and replay.weapons == state.weapons, "Semente.")
			for i: int in range(count):
				check(replay.players[i].hand == state.players[i].hand, "Mão diferente na repetição.")
	return true


func test_order() -> bool:
	var saw_tie: bool = false
	for seed_value: int in range(1, 25):
		var setup: MatchConfig = config(6, seed_value, true)
		setup.dice_count = 1
		var result: Dictionary = {}
		game.free()
		game = GameController.new()
		game.match_started.connect(func(players: Array[PlayerState], weapons: Dictionary) -> void:
			check(weapons.size() == 8 and players.size() == 6, "Apresentação da partida.")
			for player: PlayerState in players:
				check(player.hand.is_empty() and player.notepad == null, "Mão pública."))
		game.order_determined.connect(func(order: Array[int], rolls: Dictionary) -> void:
			result.order = order
			result.rolls = rolls)
		check(game.start_match(setup).is_empty(), "Sorteio.")
		var contenders: Array = range(6)
		var round_index: int = 0
		while contenders.size() > 1:
			var best: int = 0
			var winners: Array = []
			for i: int in range(6):
				var rolls: Array = result.rolls[i]
				check((rolls.size() > round_index) == (i in contenders), "Desempate indevido.")
				if i in contenders:
					var value: int = rolls[round_index][0]
					check(value >= 1 and value <= 6, "Dado inválido.")
					if value > best:
						winners.clear()
						best = value
					if value == best:
						winners.append(i)
			contenders = winners
			round_index += 1
		for i: int in range(6):
			check(result.order[i] == (contenders[0] + i) % 6, "Ordem horária.")
		check(game.state.current_index == contenders[0], "Primeiro jogador.")
		if round_index > 1:
			saw_tie = true
			break
	check(saw_tie, "Nenhum desempate exercitado.")
	return true


func test_paths() -> bool:
	var graph: BoardGraph = BoardGraph.new(AssetRegistry.board)
	var origin: Vector2i = Vector2i(8, 0)
	var all: Dictionary = graph.compute_reachable_targets(&"", origin, 784, {})
	check(all.corridor_paths.size() == 340 and not all.corridor_paths.has(origin), "Conectividade da origem.")
	check(all.room_entries.size() == 11, "Acesso aos 11 locais.")
	for cell: Vector2i in all.corridor_paths:
		var reachable: Dictionary = graph.compute_reachable_targets(&"", cell, 784, {})
		check(reachable.corridor_paths.size() == 340 and reachable.room_entries.size() == 11, "Grafo desconectado.")
		var path: Array[Vector2i] = all.corridor_paths[cell]
		var previous: Vector2i = origin
		for step: Vector2i in path:
			check(graph.is_walkable_corridor(step) and (step - previous).length_squared() == 1, "Atalho ou diagonal.")
			previous = step
		check(previous == cell, "Fim do caminho.")
	var blocked: Dictionary = {Vector2i(8, 1): true}
	var limited: Dictionary = graph.compute_reachable_targets(&"", origin, 2, blocked)
	check(not limited.corridor_paths.has(Vector2i(8, 1)), "Casa ocupada.")
	check(not limited.corridor_paths.has(Vector2i(8, 2)), "Saltou um peão.")
	var secrets: Dictionary = {
		&"jardim_de_inverno": &"escritorio", &"escritorio": &"jardim_de_inverno",
		&"adega": &"area_da_piscina", &"area_da_piscina": &"adega"
	}
	var doors: int = 0
	for id: StringName in AssetRegistry.board.rooms:
		check(graph.get_secret_target(id) == secrets.get(id, &""), "Passagem: %s." % id)
		var occupied: Dictionary = {}
		for door: Dictionary in graph.get_door_entries(id):
			doors += 1
			check(graph.get_room_at(door.cell) == id and graph.is_walkable_corridor(door.outside), "Soleira.")
			var one: Dictionary = graph.compute_reachable_targets(&"", door.outside, 1, {})
			check(one.room_entries[id] == [door.cell], "Custo de entrada.")
			check(not one.corridor_paths.has(door.cell), "Entrada tratada como corredor.")
			var exits: Dictionary = graph.compute_reachable_targets(id, origin, 1, occupied)
			check(exits.corridor_paths[door.outside] == [door.outside], "Saída de custo um.")
			occupied[door.outside] = true
		check(graph.get_door_blocked_status(id, occupied), "Portas bloqueadas.")
		var trapped: Dictionary = graph.compute_reachable_targets(id, origin, 12, occupied)
		check(trapped.corridor_paths.is_empty() and trapped.room_entries.is_empty(), "Atravessou bloqueio.")
		check(not graph.compute_reachable_targets(id, origin, 12, {}).room_entries.has(id), "Reentrada.")
		check(not graph.compute_reachable_targets(&"", origin, 784, {}, id).room_entries.has(id), "Local proibido.")
	check(doors == 16, "Quantidade de portas.")
	var hall: Dictionary = graph.compute_reachable_targets(&"", Vector2i(9, 13), 9, {})
	check(not hall.corridor_paths.has(Vector2i(18, 13)), "Atalho pelo Hall.")
	check(hall.room_entries[&"hall_central"].size() == 1, "Porta mais próxima.")
	return true


func test_turns() -> bool:
	var state: MatchState = start(config(3))
	check(not game.suggest(IDS[1], &"faca") and not game.step_ai(), "Ações fora de fase.")
	state.pawn_cells[IDS[0]] = Vector2i(13, 5)
	check(game.roll_dice() and not game.roll_dice(), "Rolagem dupla.")
	check(not game.move_to(Vector2i(0, 0)) and game.move_to(&"jardim_de_inverno"), "Destino inválido.")
	check(not game.use_secret_passage() and game.skip_suggestion() and game.end_turn(), "Encerrar entrada.")
	state.place_in_room(IDS[1], &"adega")
	check(game.use_secret_passage() and state.room() == &"area_da_piscina", "Passagem secreta.")
	check(not game.roll_dice() and game.skip_suggestion() and game.end_turn(), "Rolagem após passagem.")
	state.place_in_room(IDS[2], &"escritorio")
	check(game.roll_dice() and not game.use_secret_passage(), "Passagem após rolar.")
	check(game.move_to(Vector2i(13, 21)) and state.active().last_room_left_this_turn == &"escritorio", "Saída.")
	check(game.end_turn() and state.players[2].last_room_left_this_turn == &"", "Limpeza do turno.")
	state = start(config(3))
	var events: Array[int] = []
	game.no_moves_available.connect(func(index: int) -> void: events.append(index))
	state.pawn_cells[IDS[1]] = Vector2i(9, 0)
	state.pawn_cells[IDS[2]] = Vector2i(8, 1)
	check(game.roll_dice() and events == [0] and game.end_turn(), "Peão cercado.")
	state.place_in_room(IDS[1], &"cozinha")
	state.pawn_cells[IDS[2]] = Vector2i(19, 24)
	check(not game.roll_dice() and game.end_turn(), "Porta bloqueada.")
	var setup: MatchConfig = config(3)
	setup.require_hall_for_accusation = true
	state = start(setup)
	var truth: Dictionary = state.envelope
	check(not game.accuse(truth.suspect, truth.weapon, truth.room), "Acusação fora do Hall.")
	state.place_in_room(IDS[0], &"hall_central")
	check(game.accuse(truth.suspect, truth.weapon, truth.room) and state.winner_index == 0, "Vitória.")
	state = start(config(3))
	truth = state.envelope
	var wrong: StringName = IDS[0] if truth.suspect != IDS[0] else IDS[1]
	for i: int in range(3):
		check(game.accuse(wrong, truth.weapon, truth.room) and state.players[i].eliminated, "Eliminação.")
	check(state.phase == Phase.GAME_OVER and state.winner_index == -1, "Derrota coletiva.")
	return true


func test_refutation() -> bool:
	var state: MatchState = start(config(4))
	var events: Array[int] = []
	game.refutation_step_passed.connect(func(i: int) -> void: events.append(i))
	game.refutation_requested.connect(func(i: int, cards: Array[StringName], author: int) -> void:
		check(cards.is_empty() and author == 0, "Vazamento na solicitação.")
		events.append(i))
	game.refutation_completed.connect(func(record: SuggestionRecord, shown: StringName) -> void:
		check(shown == &"" and record.shown_card_id == &"", "Vazamento no resultado."))
	# Monte um palpite com uma carta do eliminado e outra do jogador seguinte.
	var guess: Dictionary = state.envelope.duplicate()
	var keys: Array[String] = ["suspect", "weapon", "room"]
	var first: StringName = state.players[2].hand[0]
	var category: int = AssetRegistry.cards[first].category
	guess[keys[category]] = first
	for id: StringName in state.players[3].hand:
		if AssetRegistry.cards[id].category != category:
			guess[keys[AssetRegistry.cards[id].category]] = id
			break
	state.players[2].eliminated = true
	state.place_in_room(IDS[0], guess.room)
	state.active().was_summoned_to_room = guess.room
	check(game.stay_if_summoned() and game.suggest(guess.suspect, guess.weapon), "Palpite após convocação.")
	check(events == [1, 2] and game.matching_cards(2) == [first], "Ordem ou primeira contestação.")
	check(not game.end_turn() and not game.refute(1, first) and not game.refute(2, &""), "Contestação indevida.")
	check(game.refute(2, first), "Eliminado não contestou.")
	check(game.suggestion_for(0, 0).shown_card_id == first and game.suggestion_for(0, 2).shown_card_id == first, "Revelação privada.")
	check(game.suggestion_for(0, 3).shown_card_id == &"" and game.suggestion_for(0).shown_card_id == &"", "Sigilo.")
	check(state.players[0].notepad.known_cards[first] == 2, "Carta revelada não registrada.")
	check(game.end_turn() and state.players[0].was_summoned_to_room == &"", "Limpeza de convocação.")
	state.place_in_room(IDS[1], &"adega")
	check(game.use_secret_passage() and game.skip_suggestion() and game.end_turn(), "Avanço após contestação.")
	check(state.current_index == 3, "Eliminado recebeu turno.")
	for index: int in [0, 1, 2, 7]:
		state = start(config(3))
		state.players[2].eliminated = true
		state.place_in_room(IDS[0], &"adega")
		check(game.use_secret_passage() and game.suggest(IDS[index], &"faca"), "Convocação.")
		check(state.pawn_rooms[IDS[index]] == &"area_da_piscina" and state.weapons[&"faca"] == &"area_da_piscina", "Peão ou arma.")
		for player: PlayerState in state.players:
			check((player.was_summoned_to_room != &"") == (index == 1 and player.index == 1), "Direito indevido.")
	state = start(config(3))
	var truth: Dictionary = state.envelope
	state.place_in_room(IDS[0], truth.room)
	state.active().was_summoned_to_room = truth.room
	state.active().last_suggestion_key = "|".join([truth.suspect, truth.weapon, truth.room])
	check(game.stay_if_summoned() and not game.suggest(truth.suspect, truth.weapon), "Repetição.")
	state.config.prevent_repeat_suggestion = false
	check(game.suggest(truth.suspect, truth.weapon) and state.history[0].refuter_index == -1, "Sem contestação.")
	check(state.active().notepad.solution.size() == 3, "Autor não deduziu o envelope.")
	check(state.players[1].notepad.solution.is_empty(), "Observador deduziu cartas privadas.")
	return true


func test_notes() -> bool:
	var state: MatchState = start(config(3))
	var notes: DeductionNotepad = state.players[0].notepad
	var record: SuggestionRecord = SuggestionRecord.new()
	record.suggester_index = 1
	record.refuter_index = 2
	record.suspect_id = state.envelope.suspect
	record.weapon_id = state.envelope.weapon
	record.room_id = state.envelope.room
	notes.observe(record, true)
	check(notes.positive_clauses.size() == 1, "Cláusula positiva.")
	var second: SuggestionRecord = record.duplicate(true)
	second.room_id = &"cozinha" if record.room_id != &"cozinha" else &"adega"
	second.refuter_index = -1
	second.passed_player_indices = [2, 0]
	notes.observe(second, true)
	check(notes.known_cards[record.room_id] == 2 and notes.positive_clauses.is_empty(), "Redução de cláusula.")
	var setup: MatchConfig = config(3)
	setup.auto_mark_notepad = false
	state = start(setup)
	notes = state.players[0].notepad
	var own: StringName = state.players[0].hand[0]
	check(notes.marks[own][0] == DeductionNotepad.Mark.EMPTY, "Bloco manual.")
	notes.cycle_mark(own, 0)
	check(notes.marks[own][0] == DeductionNotepad.Mark.NO, "Marcação manual.")
	var options: Array[StringName] = [state.players[0].hand[1], own]
	notes.shown_to[1][own] = true
	var ai: AIDetective = AIDetective.new(notes, PlayerSetup.Difficulty.MASTER, RandomNumberGenerator.new())
	check(ai.choose_refutation(options, 1) == own, "Mestre não reutilizou a revelação.")
	return true


func test_restore() -> bool:
	var state: MatchState = start(config(4, 42, true))
	check(game.roll_dice(), "Rolagem anterior ao salvamento.")
	var path: String = "user://rules_test_%d.res" % OS.get_process_id()
	check(ResourceSaver.save(game.snapshot(), path) == OK, "Falha ao salvar.")
	var saved: MatchState = ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE) as MatchState
	DirAccess.remove_absolute(path)
	for i: int in range(30):
		check(game.step_ai(), "Execução original.")
	var restored: GameController = GameController.new()
	restored.restore(saved)
	for i: int in range(30):
		check(restored.step_ai(), "Execução restaurada.")
	check(restored.state.pawn_cells == state.pawn_cells and restored.state.pawn_rooms == state.pawn_rooms
			and restored.state.weapons == state.weapons and restored.state.history.size() == state.history.size()
			and restored.snapshot().rng_state == game.snapshot().rng_state, "Divergência após carregar.")
	restored.free()
	return true
