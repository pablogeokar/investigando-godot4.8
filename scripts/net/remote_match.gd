class_name RemoteMatch
extends Node
# Ponte entre o servidor e o GameController em partidas online.
# O servidor é a autoridade: este nó envia comandos e aplica ao estado local os eventos recebidos,
# emitindo os mesmos sinais que o motor local emite. O estado local contém apenas o que este
# jogador pode saber (a própria mão, o próprio bloco e registros de palpites redigidos).
var game: GameController
var match_id := ""
var my_index := -1
var matching: Array[StringName] = []
var awaiting := false
# Último evento aplicado. Eventos antigos (já contidos no retrato) são descartados.
var last_seq := 0
# Eventos chegam a qualquer momento; só são aplicados quando a apresentação libera (sem animação em curso).
var gate: Callable = func() -> bool: return false
var _queue: Array[Dictionary] = []
func pending_events() -> int:
	return _queue.size()
func _process(_delta: float) -> void:
	# Um evento por quadro: cada um pode iniciar uma animação que fecha a porta para o próximo.
	if not _queue.is_empty() and not NetClient.syncing() and not NetClient.is_reconnecting() and gate.call():
		var event: Dictionary = _queue.pop_front()
		_apply(event.name, event.data)
func _ready() -> void:
	NetClient.game_event.connect(_on_event)
	NetClient.status_changed.connect(_on_status)
func _exit_tree() -> void:
	if NetClient.game_event.is_connected(_on_event):
		NetClient.game_event.disconnect(_on_event)
	if NetClient.status_changed.is_connected(_on_status):
		NetClient.status_changed.disconnect(_on_status)
func send_action(action: String, args: Dictionary = {}) -> bool:
	if awaiting or not NetClient.is_online() or NetClient.syncing() or game.state.phase == GameController.TurnPhase.GAME_OVER:
		return false
	awaiting = true
	NetClient.send("game." + action, args, _answered)
	return true
func _answered(ok: bool, message: Dictionary) -> void:
	awaiting = false
	if not ok:
		game.remote_notice.emit(str(message.get("message", "Ação recusada pelo servidor.")))
	game.remote_changed.emit()
func _on_status(status: int) -> void:
	if status == NetClient.Status.OFFLINE:
		awaiting = false
		game.remote_notice.emit("Conexão perdida. Tentando reconectar…")
	elif status == NetClient.Status.ONLINE:
		game.remote_notice.emit("")
# ---------------------------------------------------------------- estado completo
static func _cell(value: Variant) -> Vector2i:
	return Vector2i(int(value[0]), int(value[1]))
static func _ids(values: Array) -> Array[StringName]:
	var result: Array[StringName] = []
	for value: Variant in values:
		result.append(StringName(str(value)))
	return result
static func _record(data: Dictionary) -> SuggestionRecord:
	var record := SuggestionRecord.new()
	record.turn_number = int(data.turn_number)
	record.suggester_index = int(data.suggester_index)
	record.suspect_id = StringName(str(data.suspect_id))
	record.weapon_id = StringName(str(data.weapon_id))
	record.room_id = StringName(str(data.room_id))
	record.refuter_index = int(data.refuter_index)
	record.shown_card_id = StringName(str(data.get("shown_card_id", "")))
	for index: Variant in data.passed_player_indices:
		record.passed_player_indices.append(int(index))
	return record
func load_snapshot(view: Dictionary, announce: bool, order: Array = [], rolls: Dictionary = {}, seq := 0) -> void:
	last_seq = seq
	_queue = _queue.filter(func(event: Dictionary) -> bool: return event.seq > seq)
	my_index = int(view.you)
	var state := MatchState.new()
	var config := MatchConfig.new()
	var rules: Dictionary = view.config
	config.dice_count = int(rules.dice_count)
	config.use_eight_suspects = rules.use_eight_suspects
	config.allow_stay_if_summoned = rules.allow_stay_if_summoned
	config.require_hall_for_accusation = rules.require_hall_for_accusation
	config.auto_mark_notepad = rules.auto_mark_notepad
	config.prevent_repeat_suggestion = rules.prevent_repeat_suggestion
	config.rosa_starts = rules.rosa_starts
	state.config = config
	var groups: Array = [[], [], []]
	for card: CardData in AssetRegistry.get_deck(config.use_eight_suspects):
		groups[card.category].append(card.id)
	for entry: Dictionary in view.players:
		var player := PlayerState.new()
		player.index = int(entry.index)
		player.name = str(entry.name)
		player.suspect_id = StringName(str(entry.suspect_id))
		player.eliminated = entry.eliminated
		player.was_summoned_to_room = StringName(str(entry.was_summoned_to_room))
		player.last_room_left_this_turn = StringName(str(entry.last_room_left_this_turn))
		state.players.append(player)
		var setup := PlayerSetup.new()
		setup.name = player.name
		setup.suspect_id = player.suspect_id
		config.players.append(setup)
	var me: PlayerState = state.players[my_index]
	me.hand = _ids(view.hand)
	me.last_suggestion_key = str(view.get("last_suggestion_key", ""))
	me.notepad = DeductionNotepad.new()
	me.notepad.setup(my_index, state.players.size(), groups, me.hand, config.auto_mark_notepad)
	for id: String in view.pawn_cells:
		state.pawn_cells[StringName(id)] = _cell(view.pawn_cells[id])
	for id: String in view.pawn_rooms:
		state.pawn_rooms[StringName(id)] = StringName(str(view.pawn_rooms[id]))
	for id: String in view.weapons:
		state.weapons[StringName(id)] = StringName(str(view.weapons[id]))
	state.phase = _phase(str(view.phase))
	state.turn_number = int(view.turn_number)
	state.current_index = int(view.current_index)
	for value: Variant in view.dice:
		state.dice.append(int(value))
	state.winner_index = int(view.winner_index)
	for entry: Dictionary in view.history:
		var record := _record(entry)
		state.history.append(record)
		me.notepad.observe(record, true)
	if view.get("pending") is Dictionary:
		state.pending = _record(view.pending)
	if view.get("envelope") is Dictionary:
		state.envelope = _envelope(view.envelope)
	game.state = state
	_restore_matching(view)
	game.graph = BoardGraph.new(AssetRegistry.board)
	game._targets = {}
	if state.phase == GameController.TurnPhase.SELECTING_MOVE and game.is_local_turn():
		game._targets = game._routes(GameRules.total(state.dice))
	awaiting = false
	if announce:
		var roster: Array[PlayerState] = []
		for player: PlayerState in state.players:
			roster.append(player.public_copy())
		game.match_started.emit(roster, state.weapons.duplicate())
		var sequence: Array[int] = []
		for value: Variant in order:
			sequence.append(int(value))
		game.order_determined.emit(sequence, rolls)
		game.turn_started.emit(state.current_index, game.available_actions())
static func _phase(name: String) -> int:
	return GameController.TurnPhase.get(name, GameController.TurnPhase.IDLE)
static func _envelope(data: Dictionary) -> Dictionary:
	return {"suspect": StringName(str(data.suspect)), "weapon": StringName(str(data.weapon)),
			"room": StringName(str(data.room))}
# ---------------------------------------------------------------- eventos
func _on_event(event_name: String, data: Dictionary, seq: int) -> void:
	# Presença é efêmera. Servidores anteriores usavam o mesmo número
	# para este aviso e para a jogada seguinte.
	if event_name == "player_connection":
		_apply(event_name, data)
		return
	if seq > 0 and seq <= last_seq:
		return
	if seq > last_seq + 1 and last_seq > 0:
		# Não aplique uma ação sem o evento que definiu a fase anterior.
		NetClient.request_sync()
		return
	if seq > 0:
		last_seq = seq
	_queue.append({"name": event_name, "data": data, "seq": seq})
func _apply(event_name: String, data: Dictionary) -> void:
	if game == null or game.state.players.is_empty():
		return
	match event_name:
		"turn_started":
			_turn(data)
		"dice_rolled":
			_dice(data)
		"pawn_moved":
			_moved(data)
		"secret_passage":
			_passage(data)
		"phase_changed":
			game.state.phase = _phase(str(data.phase))
		"suggestion":
			_suggestion(data)
		"refutation_requested":
			_refutation_requested(data)
		"refutation_step_passed":
			var index := int(data.player_index)
			game.state.pending.passed_player_indices.append(index)
			game.refutation_step_passed.emit(index)
		"refutation_completed":
			_refutation_completed(data)
		"player_eliminated":
			_eliminated(data)
		"game_over":
			_game_over(data)
		"player_connection":
			var who := int(data.player_index)
			game.state.players[who].connected = data.connected
			game.player_connection_changed.emit(who, data.connected)
	game.remote_changed.emit()
func _turn(data: Dictionary) -> void:
	var state := game.state
	var previous := state.active()
	previous.was_summoned_to_room = &""
	previous.last_room_left_this_turn = &""
	state.current_index = int(data.player_index)
	state.turn_number = int(data.turn_number)
	state.dice.clear()
	game._targets = {}
	state.phase = GameController.TurnPhase.TURN_START
	game.turn_started.emit(state.current_index, game.available_actions())
func _dice(data: Dictionary) -> void:
	var state := game.state
	var index := int(data.player_index)
	var values: Array[int] = []
	for value: Variant in data.values:
		values.append(int(value))
	state.dice = values
	game.dice_rolled.emit(index, values.duplicate(), int(data.total))
	if data.no_moves:
		state.phase = GameController.TurnPhase.ACCUSATION_PHASE
		game.no_moves_available.emit(index)
		return
	state.phase = GameController.TurnPhase.SELECTING_MOVE
	if game.is_local_turn():
		game._targets = game._routes(int(data.total))
		var cells: Array[Vector2i] = []
		var rooms: Array[StringName] = []
		cells.assign(game._targets.corridor_paths.keys())
		rooms.assign(game._targets.room_entries.keys())
		game.reachable_targets_ready.emit(cells, rooms)
func _moved(data: Dictionary) -> void:
	var state := game.state
	var player: PlayerState = state.players[int(data.player_index)]
	var path: Array[Vector2i] = []
	for cell: Variant in data.path:
		path.append(_cell(cell))
	var entered := StringName(str(data.entered))
	var origin: StringName = state.pawn_rooms.get(player.suspect_id, &"")
	if entered == &"":
		state.pawn_rooms.erase(player.suspect_id)
		state.pawn_cells[player.suspect_id] = path.back()
	else:
		state.place_in_room(player.suspect_id, entered)
	player.last_room_left_this_turn = origin
	game._targets = {}
	state.phase = GameController.TurnPhase.MOVING_PAWN
	game.pawn_moved_along_path.emit(player.suspect_id, path.duplicate(), entered)
	state.phase = GameController.TurnPhase.ACCUSATION_PHASE if entered == &"" else GameController.TurnPhase.SUGGESTION_PHASE
func _passage(data: Dictionary) -> void:
	var state := game.state
	var player: PlayerState = state.players[int(data.player_index)]
	var origin := StringName(str(data.from))
	var target := StringName(str(data.to))
	state.phase = GameController.TurnPhase.MOVING_PAWN
	player.last_room_left_this_turn = origin
	state.place_in_room(player.suspect_id, target)
	game.pawn_teleported_secret.emit(player.suspect_id, origin, target)
	state.phase = GameController.TurnPhase.SUGGESTION_PHASE
func _suggestion(data: Dictionary) -> void:
	var state := game.state
	var record := _record(data.record)
	state.pending = record
	state.phase = GameController.TurnPhase.REFUTATION_WAITING
	if record.suggester_index == my_index:
		state.players[my_index].last_suggestion_key = "|".join([record.suspect_id, record.weapon_id, record.room_id])
	if state.pawn_rooms.get(record.suspect_id, &"") != record.room_id:
		state.place_in_room(record.suspect_id, record.room_id)
		var summoned := int(data.summoned_index)
		if summoned >= 0:
			state.players[summoned].was_summoned_to_room = record.room_id
	state.weapons[record.weapon_id] = record.room_id
	game.pawn_and_weapon_summoned.emit(record.suspect_id, record.weapon_id, record.room_id)
	game.suggestion_announced.emit(record.for_player())
func _restore_matching(data: Dictionary) -> void:
	matching = []
	var pending := game.state.pending
	if not pending or pending.refuter_index != my_index:
		return
	matching = _ids(data.get("matching_cards", []))
	if matching.is_empty():
		# Use somente a mão local. O servidor continua validando a escolha.
		matching = GameRules.matches(game.local_player().hand, pending.ids())


func _refutation_requested(data: Dictionary) -> void:
	var refuter := int(data.refuter_index)
	game.state.pending.refuter_index = refuter
	_restore_matching(data)
	var redacted: Array[StringName] = []
	game.refutation_requested.emit(refuter, redacted, int(data.suggester_index))
func _refutation_completed(data: Dictionary) -> void:
	var state := game.state
	var record := _record(data.record)
	state.history.append(record)
	state.pending = null
	state.phase = GameController.TurnPhase.ACCUSATION_PHASE
	matching = []
	state.players[my_index].notepad.observe(record, true)
	game.refutation_completed.emit(record.for_player(), &"")
func _eliminated(data: Dictionary) -> void:
	var index := int(data.player_index)
	game.state.players[index].eliminated = true
	var guess: Dictionary = {}
	var raw: Dictionary = data.get("guess", {})
	for key: String in raw:
		guess[key] = StringName(str(raw[key]))
	if data.get("abandoned", false):
		guess["abandoned"] = true
	game.player_eliminated.emit(index, guess)
func _game_over(data: Dictionary) -> void:
	var state := game.state
	state.winner_index = int(data.winner_index)
	state.envelope = _envelope(data.solution)
	state.phase = GameController.TurnPhase.GAME_OVER
	game._targets = {}
	game.game_over.emit(state.winner_index, state.envelope.duplicate(), str(data.reason))
