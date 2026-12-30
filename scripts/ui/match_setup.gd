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
	var compact := U.is_compact(self)
	# Em celular (inclusive deitado) as regras ficam recolhidas atrás do botão "Regras".
	var narrow := compact or U.viewport_size(self).x < 940.0
	for id: StringName in AssetRegistry.board.spawns:
		if AssetRegistry.cards[id].classic_six:
			ids.append(id)
	ids.append_array([&"madame_violeta", &"delegado_moura"])
	var body := U.modal(self, "Nova partida", 1070)
	var header: Container = U.flow(body, 10, 8) if compact else U.box(body, true, 12)
	if header is BoxContainer:
		(header as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	U.label(header, "Participantes", 15 if compact else 17, U.BRASS_LIGHT, true)
	count = U.option(header, ["3", "4", "5", "6", "7", "8"], 3)
	full = U.toggle(header, "Oito suspeitos", true)
	var columns := U.box(body, not narrow, 12 if compact else 22)
	_players = U.box(columns, false, 8)
	_players.size_flags_horizontal = SIZE_EXPAND_FILL
	var side := U.ornate_panel(columns, 14 if compact else 18, Color("#18212ef7"), 16.0 if compact else 20.0, U.BRASS)
	if narrow:
		side.visible = false
	var fields := U.box(side, false, 8 if compact else 10)
	U.label(fields, "Regras da partida", 18 if compact else 21, U.BRASS_LIGHT, true)
	U.divider(fields, false, 180.0, 14.0 if compact else 16.0)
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
	error = U.label(body, "", 15 if compact else 16, U.BRASS_LIGHT, true)
	error.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var actions: Container = U.flow(body, 10, 8) if compact else U.box(body, true, 14)
	if actions is BoxContainer:
		(actions as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	U.button(actions, "Voltar", back_requested.emit, U.WALNUT)
	U.button(actions, "Iniciar investigação", _submit, U.GOLD, U.sprite("icon_magnifier"), 22)
	_refresh()


func _seat(i: int) -> void:
	var compact := U.is_compact(self)
	var narrow := U.viewport_size(self).x < 720.0
	var names: Array[String] = []
	for id: StringName in ids:
		names.append(AssetRegistry.cards[id].display_name)
	if narrow:
		var card := U.panel(_players, 8, Color("#1f1610e8"))
		var stack := U.box(card, false, 6)
		var top := U.box(stack, true, 8)
		U.label(top, str(i + 1), 15, U.BRASS_LIGHT, true).custom_minimum_size.x = 18
		var portrait := U.portrait(top, ids[i], 42)
		var suspect := U.option(top, names, i)
		suspect.size_flags_horizontal = SIZE_EXPAND_FILL
		suspect.clip_text = true
		var kind := U.option(top, ["Humano", "IA"], mini(i, 1))
		# Linha de baixo: nome e nível dividem a largura, cada seletor com uma única opção curta ao lado.
		var bottom := U.box(stack, true, 6)
		var field := LineEdit.new()
		field.text = names[i]
		field.max_length = 22
		field.size_flags_horizontal = SIZE_EXPAND_FILL
		bottom.add_child(field)
		var level := U.option(bottom, ["Novato", "Detetive", "Mestre"], 1)
		level.custom_minimum_size.x = kind.get_combined_minimum_size().x
		level.disabled = i == 0
		kind.item_selected.connect(func(value: int) -> void: level.disabled = value == 0)
		seats.append({"row": card, "portrait": portrait, "suspect": suspect, "field": field,
				"kind": kind, "level": level, "index": i})
		suspect.item_selected.connect(_choose.bind(i))
		return
	var row := U.box(_players, true, 7 if compact else 9)
	U.label(row, str(i + 1), 15 if compact else 16, U.BRASS_LIGHT, true).custom_minimum_size.x = 22
	var portrait := U.portrait(row, ids[i], 42 if compact else 50)
	var suspect := U.option(row, names, i)
	suspect.custom_minimum_size.x = 160 if compact else 223
	var field := LineEdit.new()
	field.text = names[i]
	field.max_length = 22
	field.custom_minimum_size.x = 130 if compact else 181
	if compact:
		field.size_flags_horizontal = SIZE_EXPAND_FILL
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
	seat.portrait.texture = U.portrait_texture(ids[index])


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
