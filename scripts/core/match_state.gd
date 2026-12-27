class_name MatchState
extends Resource

# Snapshot privado. Nunca enviar o estado completo a observadores ou à IA.
@export_storage var config: MatchConfig
@export_storage var players: Array[PlayerState] = []
@export_storage var envelope: Dictionary = {}
@export_storage var pawn_cells: Dictionary[StringName, Vector2i] = {}
@export_storage var pawn_rooms: Dictionary[StringName, StringName] = {}
@export_storage var weapons: Dictionary[StringName, StringName] = {}
@export_storage var phase: int
@export_storage var turn_number: int = 0
@export_storage var current_index: int
@export_storage var dice: Array[int] = []
@export_storage var history: Array[SuggestionRecord] = []
@export_storage var pending: SuggestionRecord
@export_storage var winner_index: int = -1
@export_storage var rng_state: int


func active() -> PlayerState:
	return players[current_index]


func room() -> StringName:
	return pawn_rooms.get(active().suspect_id, &"")


func cell() -> Vector2i:
	return pawn_cells.get(active().suspect_id, Vector2i(-1, -1))


func occupied() -> Dictionary:
	var cells: Dictionary = {}
	for id: StringName in pawn_cells:
		if id != active().suspect_id:
			cells[pawn_cells[id]] = true
	return cells


func place_in_room(id: StringName, destination: StringName) -> void:
	pawn_cells.erase(id)
	pawn_rooms[id] = destination


func deal(deck: Array[CardData], layout: BoardLayout, rng: RandomNumberGenerator) -> void:
	var groups: Array = [[], [], []]
	for card: CardData in deck:
		groups[card.category].append(card.id)
		if card.category == CardData.Category.SUSPECT:
			pawn_cells[card.id] = layout.spawns[card.id]
	var remaining: Array[StringName] = []
	var hidden: Array[StringName] = []
	for group: Array in groups:
		var ids: Array[StringName] = []
		ids.assign(group)
		GameRules.shuffle(ids, rng)
		hidden.append(ids.pop_back())
		remaining.append_array(ids)
	envelope = GameRules.combination(hidden[0], hidden[1], hidden[2])
	GameRules.shuffle(remaining, rng)
	var locations: Array[StringName] = []
	locations.assign(groups[CardData.Category.ROOM])
	GameRules.shuffle(locations, rng)
	for id: StringName in groups[CardData.Category.WEAPON]:
		weapons[id] = locations.pop_back()
	for setup: PlayerSetup in config.players:
		var player: PlayerState = PlayerState.new()
		player.index = players.size()
		player.name = setup.name
		player.suspect_id = setup.suspect_id
		player.is_ai = setup.is_ai
		player.ai_difficulty = setup.ai_difficulty
		players.append(player)
	for i: int in range(remaining.size()):
		players[i % players.size()].hand.append(remaining[i])
	for player: PlayerState in players:
		player.notepad = DeductionNotepad.new()
		player.notepad.setup(player.index, players.size(), groups, player.hand, config.auto_mark_notepad)
