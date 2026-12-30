extends Node

const CARD_DIR: String = "res://data/cards/"
const LAYOUT: JSON = preload("res://data/board/board_layout.json")

var cards: Dictionary[StringName, CardData] = {}
var board: BoardLayout


func _ready() -> void:
	# A fonte padrão do Godot não tem ✓ ✗ ◆ ★ →. No desktop o sistema supre, no navegador não.
	var symbols: Font = load("res://assets/fonts/DejaVuSans.ttf")
	if symbols and symbols not in ThemeDB.fallback_font.fallbacks:
		var fallbacks := ThemeDB.fallback_font.fallbacks
		fallbacks.append(symbols)
		ThemeDB.fallback_font.fallbacks = fallbacks
	var error: String = _load_assets()
	if not error.is_empty():
		push_error("Falha ao carregar os dados de Investigando: " + error)


func _load_assets() -> String:
	var index: Dictionary[StringName, CardData] = {}
	var files: PackedStringArray = ResourceLoader.list_directory(CARD_DIR)
	files.sort()
	var counts: Array[int] = [0, 0, 0]
	for file: String in files:
		if not file.ends_with(".tres"):
			continue
		var card: CardData = load(CARD_DIR + file) as CardData
		if card == null or card.id.is_empty() or card.id != file.get_basename() \
				or card.display_name.strip_edges().is_empty() or card.texture == null \
				or card.category not in CardData.Category.values() or index.has(card.id):
			return "Carta inválida ou duplicada: %s." % file
		if card.classic_six != (card.id not in [&"delegado_moura", &"madame_violeta"]):
			return "Modo clássico incorreto para %s." % card.id
		index[card.id] = card
		counts[card.category] += 1
	if counts != [8, 8, 11]:
		return "Esperados 8 suspeitos, 8 armas e 11 locais."
	var layout: BoardLayout = BoardLayout.new()
	var error: String = layout.parse(LAYOUT.data, index)
	if not error.is_empty():
		return error
	cards = index
	board = layout
	return ""


func get_deck(use_eight_suspects: bool = true) -> Array[CardData]:
	var deck: Array[CardData] = []
	for card: CardData in cards.values():
		if use_eight_suspects or card.classic_six:
			deck.append(card)
	return deck
