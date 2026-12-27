class_name MatchConfig
extends Resource

@export_range(1, 2) var dice_count: int = 2
@export var use_eight_suspects: bool = true
@export var allow_stay_if_summoned: bool = true
@export var require_hall_for_accusation: bool = false
@export var auto_mark_notepad: bool = true
@export var prevent_repeat_suggestion: bool = true
@export var rosa_starts: bool = false
@export var seed_value: int = 0
@export var players: Array[PlayerSetup] = []


func validate(cards: Dictionary[StringName, CardData]) -> String:
	if dice_count not in [1, 2] or seed_value < 0:
		return "Escolha um ou dois dados e uma semente não negativa."
	var limit: int = 8 if use_eight_suspects else 6
	if players.size() < 3 or players.size() > limit:
		return "A partida exige de 3 a %d participantes." % limit
	var chosen: Array[StringName] = []
	for player: PlayerSetup in players:
		if player == null or player.name.strip_edges().is_empty():
			return "Informe o nome de cada participante."
		var card: CardData = cards.get(player.suspect_id)
		if card == null or card.category != CardData.Category.SUSPECT:
			return "Suspeito inválido para %s." % player.name
		if not use_eight_suspects and not card.classic_six:
			return "%s não participa do modo clássico." % card.display_name
		if card.id in chosen:
			return "Suspeito repetido: %s." % card.display_name
		if player.is_ai and player.ai_difficulty not in PlayerSetup.Difficulty.values():
			return "Dificuldade inválida para %s." % player.name
		chosen.append(card.id)
	if rosa_starts and &"srta_rosa" not in chosen:
		return "A ordem clássica exige que alguém jogue com a Srta. Rosa."
	return ""
