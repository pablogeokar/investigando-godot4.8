class_name PlayerState
extends Resource

@export_storage var index: int
@export_storage var name: String
@export_storage var suspect_id: StringName
@export_storage var is_ai: bool
@export_storage var ai_difficulty: int
@export_storage var hand: Array[StringName] = []
@export_storage var eliminated: bool = false
@export_storage var was_summoned_to_room: StringName
@export_storage var last_room_left_this_turn: StringName
@export_storage var last_suggestion_key: String
@export_storage var notepad: DeductionNotepad
# Apenas partidas online: false enquanto o jogador está sem conexão.
var connected: bool = true


func public_copy() -> PlayerState:
	var copy: PlayerState = PlayerState.new()
	copy.index = index
	copy.name = name
	copy.suspect_id = suspect_id
	copy.is_ai = is_ai
	copy.ai_difficulty = ai_difficulty
	copy.eliminated = eliminated
	return copy
