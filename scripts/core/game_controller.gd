class_name GameController
extends Node

signal match_started(players: Array[PlayerState], initial_weapons: Dictionary)
signal order_determined(order_indices: Array[int], rolls: Dictionary)
signal turn_started(player_index: int, available_actions: Dictionary)
signal physical_roll_requested(count: int)
signal dice_rolled(player_index: int, values: Array[int], total: int)
signal reachable_targets_ready(corridor_cells: Array[Vector2i], room_ids: Array[StringName])
signal no_moves_available(player_index: int)
signal pawn_moved_along_path(suspect_id: StringName, path: Array[Vector2i], entered_room: StringName)
signal pawn_teleported_secret(suspect_id: StringName, from_room: StringName, to_room: StringName)
signal pawn_and_weapon_summoned(suspect_id: StringName, weapon_id: StringName, room_id: StringName)
signal suggestion_announced(record: SuggestionRecord)
signal refutation_requested(refuter_index: int, matching_cards: Array[StringName], suggester_index: int)
signal refutation_step_passed(player_index: int)
signal refutation_completed(record: SuggestionRecord, revealed_card_to_suggester: StringName)
signal player_eliminated(player_index: int, wrong_accusation: Dictionary)
signal game_over(winner_index: int, solution: Dictionary, reason: String)
# Partidas online
signal remote_changed
signal remote_notice(text: String)
signal player_connection_changed(player_index: int, connected: bool)

enum TurnPhase {
	IDLE, SETUP, ROLL_FOR_ORDER, TURN_START, ROLLING_DICE, SELECTING_MOVE,
	MOVING_PAWN, SUGGESTION_PHASE, REFUTATION_WAITING, ACCUSATION_PHASE, END_TURN, GAME_OVER
}

var state: MatchState = MatchState.new()
var graph: BoardGraph
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _targets: Dictionary = {}
# Preenchido apenas em partidas online. O servidor decide; este objeto envia comandos e aplica eventos.
var remote: RemoteMatch = null
func attach_remote() -> RemoteMatch:
	if remote == null:
		remote = RemoteMatch.new()
		remote.game = self
		add_child(remote)
	return remote
func is_remote() -> bool:
	return remote != null
# Verdadeiro quando esta tela controla o jogador da vez (humano local ou o próprio jogador online).
func is_local_turn() -> bool:
	if remote:
		return state.current_index == remote.my_index
	return not state.active().is_ai
# Jogador cujas cartas e bloco esta tela pode mostrar.
func local_player() -> PlayerState:
	return state.players[remote.my_index] if remote else state.active()


func start_match(config: MatchConfig) -> String:
	if state.phase not in [TurnPhase.IDLE, TurnPhase.GAME_OVER]:
		return "Já existe uma partida em andamento."
	var error: String = config.validate(AssetRegistry.cards)
	if not error.is_empty():
		return error
	state = MatchState.new()
	state.config = config.duplicate(true)
	state.phase = TurnPhase.SETUP
	graph = BoardGraph.new(AssetRegistry.board)
	if config.seed_value == 0:
		_rng.randomize()
	else:
		_rng.seed = config.seed_value
	state.deal(AssetRegistry.get_deck(config.use_eight_suspects), AssetRegistry.board, _rng)
	var roster: Array[PlayerState] = []
	for player: PlayerState in state.players:
		roster.append(player.public_copy())
	match_started.emit(roster, state.weapons.duplicate())
	_determine_order()
	_begin_turn()
	return ""


func _determine_order() -> void:
	state.phase = TurnPhase.ROLL_FOR_ORDER
	var contenders: Array[int] = []
	var rolls: Dictionary = {}
	for player: PlayerState in state.players:
		if not state.config.rosa_starts or player.suspect_id == &"srta_rosa":
			contenders.append(player.index)
	while contenders.size() > 1:
		var highest: int = 0
		var leaders: Array[int] = []
		for i: int in contenders:
			var values: Array[int] = GameRules.roll(state.config.dice_count, _rng)
			if not rolls.has(i):
				rolls[i] = []
			rolls[i].append(values)
			var total: int = GameRules.total(values)
			if total > highest:
				highest = total
				leaders.clear()
			if total == highest:
				leaders.append(i)
		contenders = leaders
	state.current_index = contenders[0]
	var order: Array[int] = []
	for i: int in range(state.players.size()):
		order.append((state.current_index + i) % state.players.size())
	order_determined.emit(order, rolls)


func _begin_turn() -> void:
	state.turn_number += 1
	state.dice.clear()
	_targets.clear()
	state.phase = TurnPhase.TURN_START
	turn_started.emit(state.current_index, available_actions())


func available_actions() -> Dictionary:
	var start: bool = state.phase == TurnPhase.TURN_START
	var room: StringName = state.room()
	var secret: StringName = graph.get_secret_target(room)
	var blocked: bool = graph.get_door_blocked_status(room, state.occupied())
	return {
		"can_roll": start and not blocked,
		"can_secret_passage": start and secret != &"",
		"secret_target": secret,
		"can_stay_suggest": start and state.config.allow_stay_if_summoned and room != &""
				and state.active().was_summoned_to_room == room,
		"can_accuse": (start or state.phase == TurnPhase.ACCUSATION_PHASE)
				and GameRules.can_accuse(state.config, room),
		"doors_blocked": blocked,
	}


func _routes(steps: int) -> Dictionary:
	return graph.compute_reachable_targets(state.room(), state.cell(), steps, state.occupied(), state.room())


func roll_dice() -> bool:
	if remote:
		return remote.send_action("roll_dice")
	if state.phase != TurnPhase.TURN_START or not available_actions().can_roll:
		return false
	state.phase = TurnPhase.ROLLING_DICE
	if state.config.seed_value == 0 and physical_roll_requested.has_connections():
		physical_roll_requested.emit(state.config.dice_count)
		return true
	return finish_roll(GameRules.roll(state.config.dice_count, _rng))


func _remote_move(destination: Variant) -> bool:
	if destination is Vector2i:
		return remote.send_action("move_to", {"cell": [destination.x, destination.y]})
	return remote.send_action("move_to", {"room": String(destination)})
func movement_targets() -> Dictionary:
	if state.phase != TurnPhase.SELECTING_MOVE:
		return {}
	return _targets.duplicate(true)


func finish_roll(values: Array[int]) -> bool:
	if state.phase != TurnPhase.ROLLING_DICE or values.size() != state.config.dice_count:
		return false
	for value: int in values:
		if value < 1 or value > 6:
			return false
	state.dice = values.duplicate()
	var total: int = GameRules.total(state.dice)
	dice_rolled.emit(state.current_index, state.dice.duplicate(), total)
	_targets = _routes(total)
	if _targets.corridor_paths.is_empty() and _targets.room_entries.is_empty():
		state.phase = TurnPhase.ACCUSATION_PHASE
		no_moves_available.emit(state.current_index)
	else:
		state.phase = TurnPhase.SELECTING_MOVE
		var cells: Array[Vector2i] = []
		var rooms: Array[StringName] = []
		cells.assign(_targets.corridor_paths.keys())
		rooms.assign(_targets.room_entries.keys())
		reachable_targets_ready.emit(cells, rooms)
	return true


func move_to(destination: Variant) -> bool:
	if remote:
		return _remote_move(destination)
	if state.phase != TurnPhase.SELECTING_MOVE:
		return false
	var path: Array[Vector2i]
	var entered: StringName = &""
	var player: PlayerState = state.active()
	var origin: StringName = state.room()
	if destination is Vector2i and _targets.corridor_paths.has(destination):
		path = _targets.corridor_paths[destination]
		state.pawn_rooms.erase(player.suspect_id)
		state.pawn_cells[player.suspect_id] = destination
	elif destination is StringName and _targets.room_entries.has(destination):
		entered = destination
		path = _targets.room_entries[destination]
		state.place_in_room(player.suspect_id, entered)
	else:
		return false
	player.last_room_left_this_turn = origin
	state.phase = TurnPhase.MOVING_PAWN
	pawn_moved_along_path.emit(player.suspect_id, path.duplicate(), entered)
	state.phase = TurnPhase.ACCUSATION_PHASE if entered == &"" else TurnPhase.SUGGESTION_PHASE
	return true


func use_secret_passage() -> bool:
	if remote:
		return remote.send_action("secret_passage")
	if state.phase != TurnPhase.TURN_START or not available_actions().can_secret_passage:
		return false
	var origin: StringName = state.room()
	var target: StringName = graph.get_secret_target(origin)
	state.phase = TurnPhase.MOVING_PAWN
	state.active().last_room_left_this_turn = origin
	state.place_in_room(state.active().suspect_id, target)
	pawn_teleported_secret.emit(state.active().suspect_id, origin, target)
	state.phase = TurnPhase.SUGGESTION_PHASE
	return true


func stay_if_summoned() -> bool:
	if remote:
		return remote.send_action("stay_suggest")
	if state.phase != TurnPhase.TURN_START or not available_actions().can_stay_suggest:
		return false
	state.phase = TurnPhase.SUGGESTION_PHASE
	return true


func skip_suggestion() -> bool:
	if remote:
		return remote.send_action("skip_suggestion")
	if state.phase != TurnPhase.SUGGESTION_PHASE:
		return false
	state.phase = TurnPhase.ACCUSATION_PHASE
	return true


func suggest(suspect: StringName, weapon: StringName) -> bool:
	if remote:
		return remote.send_action("suggest", {"suspect": String(suspect), "weapon": String(weapon)})
	if state.phase != TurnPhase.SUGGESTION_PHASE:
		return false
	var room: StringName = state.room()
	var guess: Dictionary = GameRules.combination(suspect, weapon, room)
	if not GameRules.is_valid(AssetRegistry.cards, guess, state.config.use_eight_suspects):
		return false
	var key: String = "|".join([suspect, weapon, room])
	if state.config.prevent_repeat_suggestion and state.active().last_suggestion_key == key:
		return false
	state.active().last_suggestion_key = key
	var record: SuggestionRecord = SuggestionRecord.new()
	record.turn_number = state.turn_number
	record.suggester_index = state.current_index
	record.suspect_id = suspect
	record.weapon_id = weapon
	record.room_id = room
	state.pending = record
	state.phase = TurnPhase.REFUTATION_WAITING
	if state.pawn_rooms.get(suspect, &"") != room:
		state.place_in_room(suspect, room)
		for player: PlayerState in state.players:
			if player.suspect_id == suspect and not player.eliminated and player != state.active():
				player.was_summoned_to_room = room
	state.weapons[weapon] = room
	pawn_and_weapon_summoned.emit(suspect, weapon, room)
	suggestion_announced.emit(record.for_player())
	for offset: int in range(1, state.players.size()):
		var i: int = (state.current_index + offset) % state.players.size()
		if not GameRules.matches(state.players[i].hand, record.ids()).is_empty():
			record.refuter_index = i
			# A lista privada só é consultada após a troca de jogador na interface.
			var redacted: Array[StringName] = []
			refutation_requested.emit(i, redacted, state.current_index)
			return true
		record.passed_player_indices.append(i)
		refutation_step_passed.emit(i)
	_complete_refutation(&"")
	return true


func matching_cards(index: int) -> Array[StringName]:
	if remote:
		return remote.matching.duplicate() if index == remote.my_index else []
	if index < 0 or state.pending == null or state.pending.refuter_index != index:
		return []
	return GameRules.matches(state.players[index].hand, state.pending.ids())


func refute(index: int, card: StringName) -> bool:
	if remote:
		return remote.send_action("refute", {"card": String(card)})
	if state.phase != TurnPhase.REFUTATION_WAITING or card not in matching_cards(index):
		return false
	_complete_refutation(card)
	return true


func suggestion_for(history_index: int, viewer: int = -1) -> SuggestionRecord:
	if history_index < 0 or history_index >= state.history.size():
		return null
	return state.history[history_index].for_player(viewer)


func _complete_refutation(card: StringName) -> void:
	var record: SuggestionRecord = state.pending
	record.shown_card_id = card
	for player: PlayerState in state.players:
		var advanced: bool = not player.is_ai or player.ai_difficulty != PlayerSetup.Difficulty.NOVICE
		player.notepad.observe(record.for_player(player.index), advanced)
	state.history.append(record)
	state.pending = null
	state.phase = TurnPhase.ACCUSATION_PHASE
	refutation_completed.emit(record.for_player(), &"")


func accuse(suspect: StringName, weapon: StringName, room: StringName) -> bool:
	if remote:
		return remote.send_action("accuse", {"suspect": String(suspect), "weapon": String(weapon), "room": String(room)})
	if state.phase not in [TurnPhase.TURN_START, TurnPhase.ACCUSATION_PHASE] or not available_actions().can_accuse:
		return false
	var guess: Dictionary = GameRules.combination(suspect, weapon, room)
	if not GameRules.is_valid(AssetRegistry.cards, guess, state.config.use_eight_suspects):
		return false
	if guess == state.envelope:
		_finish(state.current_index)
	else:
		state.active().eliminated = true
		state.phase = TurnPhase.END_TURN
		player_eliminated.emit(state.current_index, guess)
		_advance()
	return true


func end_turn() -> bool:
	if remote:
		return remote.send_action("end_turn")
	if state.phase != TurnPhase.ACCUSATION_PHASE and not (
			state.phase == TurnPhase.TURN_START and available_actions().doors_blocked):
		return false
	_advance()
	return true


func _advance() -> void:
	state.phase = TurnPhase.END_TURN
	state.active().was_summoned_to_room = &""
	state.active().last_room_left_this_turn = &""
	for offset: int in range(1, state.players.size() + 1):
		var i: int = (state.current_index + offset) % state.players.size()
		if not state.players[i].eliminated:
			state.current_index = i
			_begin_turn()
			return
	_finish(-1)


func _finish(winner: int) -> void:
	state.phase = TurnPhase.GAME_OVER
	state.winner_index = winner
	var reason: String = "O crime ficou sem solução." if winner < 0 else "Acusação correta!"
	game_over.emit(winner, state.envelope.duplicate(), reason)


func snapshot() -> MatchState:
	state.rng_state = _rng.state
	return state.duplicate(true)


func restore(saved: MatchState) -> void:
	state = saved.duplicate(true)
	graph = BoardGraph.new(AssetRegistry.board)
	_rng.state = state.rng_state
	_targets = _routes(GameRules.total(state.dice)) if state.phase == TurnPhase.SELECTING_MOVE else {}


# Um único comando por chamada. A apresentação decide quando avançar.
func step_ai() -> bool:
	if remote:
		return false
	if state.phase in [TurnPhase.IDLE, TurnPhase.GAME_OVER]:
		return false
	var player: PlayerState = state.active()
	if state.phase == TurnPhase.REFUTATION_WAITING:
		if state.pending.refuter_index < 0:
			return false
		player = state.players[state.pending.refuter_index]
	if not player.is_ai:
		return false
	var ai: AIDetective = AIDetective.new(player.notepad, player.ai_difficulty, _rng)
	match state.phase:
		TurnPhase.REFUTATION_WAITING:
			var options: Array[StringName] = matching_cards(player.index)
			return refute(player.index, ai.choose_refutation(options, state.current_index))
		TurnPhase.TURN_START, TurnPhase.ACCUSATION_PHASE:
			var actions: Dictionary = available_actions()
			if actions.can_accuse and player.notepad.solution.size() == 3:
				var answer: Dictionary = ai.accusation()
				return accuse(answer.suspect, answer.weapon, answer.room)
			if state.phase == TurnPhase.ACCUSATION_PHASE:
				return end_turn()
			if actions.can_stay_suggest and ai.room_cost(state.room()) == 0:
				return stay_if_summoned()
			if actions.can_secret_passage and (actions.doors_blocked or ai.prefer_passage(actions.secret_target)):
				return use_secret_passage()
			return roll_dice() if actions.can_roll else end_turn()
		TurnPhase.SELECTING_MOVE:
			var target: Variant = ai.destination(_routes(BoardLayout.GRID.get_area()), GameRules.total(state.dice), _targets)
			return move_to(target)
		TurnPhase.SUGGESTION_PHASE:
			var forbidden: String = player.last_suggestion_key if state.config.prevent_repeat_suggestion else ""
			var guess: Dictionary = ai.suggestion(state.room(), forbidden)
			return suggest(guess.suspect, guess.weapon) or skip_suggestion()
	return false
