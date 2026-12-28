class_name MatchSetup
extends Control

signal start_requested(config: MatchConfig)
signal back_requested
const U = preload("res://scripts/ui/case_ui.gd")
var count: OptionButton
var full: CheckButton
var dice: OptionButton
var rules: Dictionary = {}
var seats: Array[Dictionary] = []
var ids: Array[StringName] = []
var error: Label
var _players: BoxContainer


func _ready() -> void:
	theme = U.THEME
	for id: StringName in AssetRegistry.board.spawns:
		if AssetRegistry.cards[id].classic_six:
			ids.append(id)
	ids.append_array([&"madame_violeta", &"delegado_moura"])
	var body := U.modal(self, "Nova partida", 1070)
	var header := U.box(body, true, 12)
	header.alignment = BoxContainer.ALIGNMENT_CENTER
	U.label(header, "Participantes", 17, U.BRASS_LIGHT, true)
	count = U.option(header, ["3", "4", "5", "6", "7", "8"], 3)
	full = U.toggle(header, "Oito suspeitos", true)
	var columns := U.box(body, true, 22)
	_players = U.box(columns, false, 8)
	_players.size_flags_horizontal = SIZE_EXPAND_FILL
	var side := U.ornate_panel(columns, 18, Color("#18212ef7"), 20.0, U.BRASS)
	var fields := U.box(side, false, 10)
	U.label(fields, "Regras da partida", 21, U.BRASS_LIGHT, true)
	U.divider(fields, false, 180.0, 16.0)
	dice = U.option(fields, ["1 dado", "2 dados"], 1)
	for rule: Array in [
		["allow_stay_if_summoned", "Permanecer se convocado", true],
		["require_hall_for_accusation", "Acusar apenas no Hall", false],
		["auto_mark_notepad", "Bloco automático", true],
		["prevent_repeat_suggestion", "Evitar palpite repetido", true],
		["rosa_starts", "Srta. Rosa começa", false]]:
		rules[rule[0]] = U.toggle(fields, rule[1], rule[2])
	U.button(header, "Regras", func() -> void: side.visible = not side.visible, U.WALNUT)
	for i: int in range(8):
		_seat(i)
	count.item_selected.connect(func(_i: int) -> void: _refresh())
	full.toggled.connect(func(_on: bool) -> void: _refresh())
	error = U.label(body, "", 16, U.BRASS_LIGHT, true)
	var actions := U.box(body, true, 14)
	actions.alignment = BoxContainer.ALIGNMENT_CENTER
	U.button(actions, "Voltar", back_requested.emit, U.WALNUT)
	U.button(actions, "Iniciar investigação", _submit, U.GOLD, U.sprite("icon_magnifier"), 22)
	_refresh()


func _seat(i: int) -> void:
	var row := U.box(_players, true, 9)
	U.label(row, str(i + 1), 16, U.BRASS_LIGHT, true).custom_minimum_size.x = 22
	var portrait := U.portrait(row, ids[i], 50)
	var names: Array[String] = []
	for id: StringName in ids:
		names.append(AssetRegistry.cards[id].display_name)
	var suspect := U.option(row, names, i)
	suspect.custom_minimum_size.x = 223
	var field := LineEdit.new()
	field.text = names[i]
	field.max_length = 22
	field.custom_minimum_size.x = 181
	row.add_child(field)
	var kind := U.option(row, ["Humano", "IA"], mini(i, 1))
	var level := U.option(row, ["Novato", "Detetive", "Mestre"], 1)
	level.disabled = i == 0
	kind.item_selected.connect(func(value: int) -> void: level.disabled = value == 0)
	seats.append({"row": row, "portrait": portrait, "suspect": suspect, "field": field,
			"kind": kind, "level": level, "index": i})
	suspect.item_selected.connect(_choose.bind(i))


func _assign(seat: Dictionary, index: int) -> void:
	if seat.field.text == AssetRegistry.cards[ids[seat.index]].display_name:
		seat.field.text = AssetRegistry.cards[ids[index]].display_name
	seat.index = index
	seat.suspect.select(index)
	seat.portrait.texture.atlas = AssetRegistry.cards[ids[index]].texture


func _choose(index: int, i: int) -> void:
	for other: Dictionary in seats:
		if other.index == index:
			_assign(other, seats[i].index)
			break
	_assign(seats[i], index)


func _refresh() -> void:
	var limit := 8 if full.button_pressed else 6
	count.select(mini(count.selected, limit - 3))
	for i: int in range(6):
		count.set_item_disabled(i, i + 3 > limit)
	for i: int in range(8):
		var seat := seats[i]
		seat.row.visible = i < count.selected + 3
		for j: int in range(8):
			seat.suspect.set_item_disabled(j, j >= limit)
		if i < limit and seat.index >= limit:
			for other: Dictionary in seats.slice(limit):
				if other.index < limit:
					_choose(other.index, i)
					break
	error.text = "Modo completo   ·   27 cartas" if limit == 8 else "Modo clássico   ·   25 cartas"


func configuration() -> MatchConfig:
	var config := MatchConfig.new()
	config.dice_count = dice.selected + 1
	config.use_eight_suspects = full.button_pressed
	for key: String in rules:
		config.set(key, rules[key].button_pressed)
	for seat: Dictionary in seats:
		if seat.row.visible:
			var player := PlayerSetup.new()
			player.name = seat.field.text.strip_edges()
			player.suspect_id = ids[seat.index]
			player.is_ai = seat.kind.selected == 1
			player.ai_difficulty = seat.level.selected as PlayerSetup.Difficulty
			config.players.append(player)
	return config


func _submit() -> void:
	var config := configuration()
	error.text = config.validate(AssetRegistry.cards)
	if error.text.is_empty():
		start_requested.emit(config)
