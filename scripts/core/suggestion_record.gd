class_name SuggestionRecord
extends Resource

@export_storage var turn_number: int
@export_storage var suggester_index: int
@export_storage var suspect_id: StringName
@export_storage var weapon_id: StringName
@export_storage var room_id: StringName
@export_storage var refuter_index: int = -1
@export_storage var passed_player_indices: Array[int] = []
@export_storage var shown_card_id: StringName


func ids() -> Array[StringName]:
	return [suspect_id, weapon_id, room_id]


func for_player(index: int = -1) -> SuggestionRecord:
	var copy: SuggestionRecord = duplicate(true)
	if index < 0 or index not in [suggester_index, refuter_index]:
		copy.shown_card_id = &""
	return copy
