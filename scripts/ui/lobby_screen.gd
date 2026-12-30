class_name LobbyScreen
extends Control
# Tela de multiplayer: conexão, lista de salas e sala de espera.
signal back_requested
const U = preload("res://scripts/ui/case_ui.gd")
const SUSPECTS: Array[StringName] = [&"srta_rosa", &"coronel_brandao", &"dona_branca", &"sr_marinho",
		&"professor_lima", &"dra_verde", &"madame_violeta", &"delegado_moura"]
const EIGHT_ONLY: Array[StringName] = [&"madame_violeta", &"delegado_moura"]
const MIN_READY := 3
enum View { CONNECT, ROOMS, ROOM }
var _view := View.CONNECT
var _status: Label
var _rooms: Array = []
var _rooms_box: VBoxContainer
var _url: LineEdit
var _name: LineEdit
var _timer := Timer.new()
var _content := Control.new()
var _join_code: LineEdit
var _layout := -1
func _ready() -> void:
	theme = U.THEME
	U.fill(self)
	add_child(_content)
	U.fill(_content)
	_layout = _layout_mode()
	get_viewport().size_changed.connect(_resize_form, CONNECT_DEFERRED)
	add_child(_timer)
	_timer.wait_time = 3.0
	_timer.timeout.connect(_refresh_rooms)
	_timer.start()
	NetClient.hello_received.connect(_on_hello)
	NetClient.status_changed.connect(_on_status)
	NetClient.rooms_updated.connect(_on_rooms)
	NetClient.room_updated.connect(_on_room)
	NetClient.left_room.connect(_on_left)
	NetClient.server_error.connect(func(_code: String, message: String) -> void: _say(message))
	if NetClient.is_online():
		_enter()
	else:
		_show_connect(NetClient.last_error)
func _layout_mode() -> int:
	var width := U.safe_rect(self).size.x
	return 0 if width < 720 else (1 if width < 970 else (2 if U.is_compact(self) else 3))


func _resize_form() -> void:
	if not is_inside_tree() or _layout_mode() == _layout:
		return
	_layout = _layout_mode()
	var message := _status.text
	match _view:
		View.CONNECT:
			var url := _url.text
			var player := _name.text
			_show_connect(message)
			_url.text = url
			_name.text = player
		View.ROOMS:
			var code := _join_code.text
			_show_rooms()
			_join_code.text = code
		View.ROOM:
			_show_room()
	_say(message)


func _exit_tree() -> void:
	for pair: Array in [[NetClient.hello_received, _on_hello], [NetClient.status_changed, _on_status],
			[NetClient.rooms_updated, _on_rooms], [NetClient.room_updated, _on_room],
			[NetClient.left_room, _on_left]]:
		if pair[0].is_connected(pair[1]):
			pair[0].disconnect(pair[1])
# ---------------------------------------------------------------- eventos
func _enter() -> void:
	if NetClient.in_room():
		_show_room()
	else:
		_show_rooms()
func _on_hello(_player: Dictionary) -> void:
	_enter()
func _on_status(status: int) -> void:
	if status == NetClient.Status.OFFLINE and not NetClient.is_reconnecting():
		_show_connect(NetClient.last_error)
	elif status == NetClient.Status.OFFLINE:
		_say("Reconectando…")
func _on_rooms(rooms: Array) -> void:
	_rooms = rooms
	if _view == View.ROOMS:
		_fill_rooms()
func _on_room(_room: Dictionary) -> void:
	if _view in [View.ROOMS, View.ROOM] and NetClient.in_room():
		_show_room()
func _on_left(reason: String) -> void:
	if not NetClient.is_online():
		return
	_show_rooms()
	if reason == "not_ready":
		_say("A partida começou sem você: era preciso estar pronto.")
func _say(text: String) -> void:
	if is_instance_valid(_status):
		_status.text = text
func _answer(ok: bool, message: Dictionary) -> void:
	if not ok:
		_say(str(message.get("message", "Operação recusada.")))
func _command(type: String, fields: Dictionary = {}) -> void:
	_say("")
	NetClient.send(type, fields, _answer)
func _refresh_rooms() -> void:
	if _view == View.ROOMS and NetClient.is_online():
		NetClient.send("lobby.list")
# ---------------------------------------------------------------- conexão
func _show_connect(message := "") -> void:
	_view = View.CONNECT
	U.clear(_content)
	var compact := U.is_compact(self)
	var narrow := _layout == 0
	var body := U.modal(_content, "Multiplayer", 640)
	var intro := U.label(body, "Conecte-se a um servidor para jogar com outros detetives.", 15 if compact else 17, U.CREAM)
	intro.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if narrow:
		var stack := U.box(body, false, 6)
		var l1 := U.label(stack, "Servidor", 15, U.BRASS_LIGHT, true)
		l1.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		_url = LineEdit.new()
		_url.text = NetClient.server_url
		_url.placeholder_text = NetClient.DEFAULT_URL
		_url.size_flags_horizontal = SIZE_EXPAND_FILL
		stack.add_child(_url)
		var l2 := U.label(stack, "Seu nome", 15, U.BRASS_LIGHT, true)
		l2.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		_name = LineEdit.new()
		_name.text = NetClient.player_name
		_name.max_length = 22
		_name.placeholder_text = "Detetive"
		_name.size_flags_horizontal = SIZE_EXPAND_FILL
		stack.add_child(_name)
	else:
		var form := GridContainer.new()
		form.columns = 2
		form.add_theme_constant_override("h_separation", 12)
		form.add_theme_constant_override("v_separation", 10)
		body.add_child(form)
		U.label(form, "Servidor", 16, U.BRASS_LIGHT, true)
		_url = LineEdit.new()
		_url.text = NetClient.server_url
		_url.custom_minimum_size.x = 300 if compact else 400
		_url.size_flags_horizontal = SIZE_EXPAND_FILL
		_url.placeholder_text = NetClient.DEFAULT_URL
		form.add_child(_url)
		U.label(form, "Seu nome", 16, U.BRASS_LIGHT, true)
		_name = LineEdit.new()
		_name.text = NetClient.player_name
		_name.max_length = 22
		_name.placeholder_text = "Detetive"
		_name.custom_minimum_size.x = 300 if compact else 400
		_name.size_flags_horizontal = SIZE_EXPAND_FILL
		form.add_child(_name)
	_url.custom_minimum_size.y = 44 if compact else 0
	_name.custom_minimum_size.y = 44 if compact else 0
	_status = U.label(body, message, 15 if compact else 16, U.BRASS_LIGHT)
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var actions := U.footer(body)
	U.button(actions, "Voltar", back_requested.emit, U.WALNUT)
	var connect_button := U.button(actions, "Conectar", _connect, U.GOLD, U.sprite("icon_key"), 22)
	connect_button.disabled = NetClient.is_reconnecting()
	_name.text_submitted.connect(func(_text: String) -> void: _connect())
	_url.text_submitted.connect(func(_text: String) -> void: _connect())
func _connect() -> void:
	var error := NetClient.connect_to_server(_url.text, _name.text)
	_say(error if not error.is_empty() else "Conectando…")
# ---------------------------------------------------------------- lista de salas
func _show_rooms() -> void:
	_view = View.ROOMS
	U.clear(_content)
	var compact := U.is_compact(self)
	var vp := U.viewport_size(self)
	var body := U.modal(_content, "Salas de investigação", 860)
	U.paragraph(body, "Conectado como %s" % NetClient.player_name, 14 if compact else 15, U.BRASS_LIGHT)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(0 if compact else 800, clampf(vp.y * 0.34, 130.0, 250.0) if compact else 250.0)
	scroll.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	body.add_child(scroll)
	_rooms_box = U.box(scroll, false, 8) as VBoxContainer
	_rooms_box.size_flags_horizontal = SIZE_EXPAND_FILL
	var join_row: Container = U.flow(body, 8, 8) if compact else U.box(body, true, 10)
	if join_row is BoxContainer:
		(join_row as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	U.label(join_row, "Código", 15 if compact else 16, U.BRASS_LIGHT, true)
	var code := LineEdit.new()
	_join_code = code
	code.custom_minimum_size.y = 44 if compact else 0
	code.max_length = 8
	code.placeholder_text = "ABCDE"
	code.custom_minimum_size.x = 120 if compact else 140
	join_row.add_child(code)
	var join := func() -> void:
		if not code.text.strip_edges().is_empty():
			_command("room.join", {"code": code.text.strip_edges()})
	U.button(join_row, "Entrar com código", join, U.JADE)
	code.text_submitted.connect(func(_text: String) -> void: join.call())
	_status = U.label(body, "", 15 if compact else 16, U.BRASS_LIGHT)
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var actions := U.footer(body)
	U.button(actions, "Desconectar", _disconnect, U.WALNUT)
	U.button(actions, "Atualizar", _refresh_rooms, U.WALNUT)
	U.button(actions, "Criar sala", _command.bind("room.create"), U.GOLD, U.sprite("icon_magnifier"), 22)
	_fill_rooms()
	_refresh_rooms()
func _disconnect() -> void:
	NetClient.disconnect_from_server()
	back_requested.emit()
func _fill_rooms() -> void:
	if not is_instance_valid(_rooms_box):
		return
	U.clear(_rooms_box)
	if _rooms.is_empty():
		var empty_lbl := U.label(_rooms_box, "Nenhuma sala aberta. Crie a primeira!", 16, U.CREAM)
		empty_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		return
	var narrow := _layout <= 1
	for entry: Dictionary in _rooms:
		if narrow:
			var card := U.panel(_rooms_box, 10, Color("#1d140ee8"))
			var stack := U.box(card, false, 6)
			var top := U.box(stack, true, 8)
			var title := U.label(top, str(entry.name), 16, U.BRASS_LIGHT, true)
			title.size_flags_horizontal = SIZE_EXPAND_FILL
			title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
			title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
			U.label(top, "%d/%d" % [entry.players, entry.max_players], 15, U.CREAM)
			var bot := U.box(stack, true, 8)
			var meta := U.label(bot, "por %s · %s" % [str(entry.host_name), "8 susp." if entry.config.use_eight_suspects else "Clássico"], 13, U.CREAM)
			meta.size_flags_horizontal = SIZE_EXPAND_FILL
			meta.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
			meta.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
			U.button(bot, "Entrar", _command.bind("room.join", {"code": str(entry.code)}), U.JADE)
		else:
			var row := U.box(_rooms_box, true, 12)
			row.alignment = BoxContainer.ALIGNMENT_CENTER
			var title := U.label(row, str(entry.name), 18, U.BRASS_LIGHT, true)
			title.custom_minimum_size.x = 250
			title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
			title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
			var host := U.label(row, "por " + str(entry.host_name), 15, U.CREAM)
			host.custom_minimum_size.x = 150
			host.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
			U.label(row, "%d/%d" % [entry.players, entry.max_players], 17, U.CREAM).custom_minimum_size.x = 60
			U.label(row, "8 suspeitos" if entry.config.use_eight_suspects else "Clássico", 15, U.CREAM).custom_minimum_size.x = 100
			U.button(row, "Entrar", _command.bind("room.join", {"code": str(entry.code)}), U.JADE)
# ---------------------------------------------------------------- sala
func _show_room() -> void:
	_view = View.ROOM
	U.clear(_content)
	var room := NetClient.room
	if room.is_empty():
		_show_rooms()
		return
	var compact := U.is_compact(self)
	var narrow := _layout <= 1
	var is_host := NetClient.is_host()
	var config: Dictionary = room.config
	var body := U.modal(_content, str(room.name), 1000)
	# Código e contagem em linhas separadas: um rótulo com quebra automática dentro de uma linha
	# horizontal fica sem largura e cresce na vertical, uma letra por linha.
	var header := U.box(body, true, 10)
	header.alignment = BoxContainer.ALIGNMENT_CENTER
	U.label(header, "Código da sala", 14 if compact else 15, U.CREAM)
	var code := U.brass_plaque(header, str(room.code), 20 if compact else 24, 16 if compact else 22, 5 if compact else 6)
	code.size_flags_horizontal = SIZE_SHRINK_CENTER
	code.size_flags_vertical = SIZE_SHRINK_CENTER
	var info := U.label(body, "%d/%d jogadores   •   mínimo %d prontos" % [room.members.size(), room.max_players, room.min_players], 14 if compact else 15, U.CREAM)
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var columns := U.box(body, not narrow, 12 if compact else 22)
	var list := U.box(columns, false, 8)
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	var me_ready := false
	for member: Dictionary in room.members:
		var mine: bool = member.player_id == NetClient.player_id
		if mine:
			me_ready = member.ready
		_member_row(list, member, mine, config)
	var side := U.ornate_panel(columns, 14 if compact else 18, Color("#18212ef7"), 16.0 if compact else 20.0, U.BRASS)
	var fields := U.box(side, false, 8)
	U.label(fields, "Regras da partida", 18 if compact else 20, U.BRASS_LIGHT, true)
	U.divider(fields, false, 180.0, 14.0 if compact else 16.0)
	var dice := U.option(fields, ["1 dado", "2 dados"], int(config.dice_count) - 1)
	dice.disabled = not is_host
	dice.item_selected.connect(func(index: int) -> void: _command("room.config", {"config": {"dice_count": index + 1}}))
	for rule: Array in [
			["use_eight_suspects", "Oito suspeitos"],
			["allow_stay_if_summoned", "Permanecer se convocado"],
			["require_hall_for_accusation", "Acusar apenas no Hall"],
			["auto_mark_notepad", "Bloco automático"],
			["prevent_repeat_suggestion", "Evitar palpite repetido"],
			["rosa_starts", "Srta. Rosa começa"]]:
		var key: String = rule[0]
		var toggle := U.toggle(fields, rule[1], config[key])
		toggle.disabled = not is_host
		toggle.toggled.connect(func(on: bool) -> void: _command("room.config", {"config": {key: on}}))
	_status = U.label(body, "", 15 if compact else 16, U.BRASS_LIGHT)
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var actions := U.footer(body)
	U.button(actions, "Sair da sala", _command.bind("room.leave"), U.WALNUT)
	if is_host:
		var start := U.button(actions, ("Iniciar (%d/%d)" if narrow else "Iniciar partida  (%d/%d prontos)") % [room.ready_count, MIN_READY],
				_command.bind("room.start"), U.GOLD, U.sprite("icon_magnifier"), 22)
		start.disabled = not room.can_start
		if not room.can_start:
			_say("Aguarde ao menos %d jogadores prontos para iniciar." % MIN_READY)
		else:
			_say("Quem não estiver pronto ficará de fora da partida.")
	else:
		U.button(actions, "Cancelar" if me_ready else "Estou pronto", _command.bind("room.ready", {"ready": not me_ready}),
				U.WALNUT if me_ready else U.JADE)
		_say("Aguardando o anfitrião iniciar a partida.")
	if narrow:
		# Em telas estreitas as regras vão para o fim: o botão de iniciar/pronto fica sem rolar.
		side.reparent(body, false)
func _member_row(parent: Node, member: Dictionary, mine: bool, config: Dictionary) -> void:
	var narrow := _layout == 0
	var suspect := StringName(str(member.suspect_id))
	var state := "Anfitrião" if member.is_host else ("Pronto" if member.ready else "Aguardando")
	var color := U.TEAL if member.ready else U.CREAM
	if not member.connected:
		state = "Desconectado"
		color = Color("#c9b99c")
	if narrow:
		var card := U.panel(parent, 8, Color("#1f1610e8"))
		var stack := U.box(card, false, 6)
		var top := U.box(stack, true, 8)
		U.portrait(top, suspect, 40)
		var name_label := U.label(top, ("★ " if member.is_host else "") + str(member.name) + (" (você)" if mine else ""), 15, U.CREAM, true)
		name_label.size_flags_horizontal = SIZE_EXPAND_FILL
		name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		name_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		U.label(top, state, 13, color)
		if mine:
			var taken: Array[StringName] = []
			for other: Dictionary in NetClient.room.members:
				if other.player_id != NetClient.player_id:
					taken.append(StringName(str(other.suspect_id)))
			var names: Array[String] = []
			for id: StringName in SUSPECTS:
				names.append(AssetRegistry.cards[id].display_name)
			var option := U.option(stack, names, SUSPECTS.find(suspect))
			for i: int in range(SUSPECTS.size()):
				var id := SUSPECTS[i]
				option.set_item_disabled(i, id in taken or (id in EIGHT_ONLY and not config.use_eight_suspects))
			option.item_selected.connect(func(index: int) -> void:
				_command("room.suspect", {"suspect_id": String(SUSPECTS[index])}))
		else:
			var other_name := U.label(stack, AssetRegistry.cards[suspect].display_name, 14, U.BRASS_LIGHT)
			other_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		return
	var row := U.box(parent, true, 10)
	U.portrait(row, suspect, 50)
	var name_label := U.label(row, ("★ " if member.is_host else "") + str(member.name) + ("  (você)" if mine else ""), 17, U.CREAM, true)
	name_label.custom_minimum_size.x = 200
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	name_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	if mine:
		var taken: Array[StringName] = []
		for other: Dictionary in NetClient.room.members:
			if other.player_id != NetClient.player_id:
				taken.append(StringName(str(other.suspect_id)))
		var names: Array[String] = []
		for id: StringName in SUSPECTS:
			names.append(AssetRegistry.cards[id].display_name)
		var option := U.option(row, names, SUSPECTS.find(suspect))
		option.custom_minimum_size.x = 190
		for i: int in range(SUSPECTS.size()):
			var id := SUSPECTS[i]
			option.set_item_disabled(i, id in taken or (id in EIGHT_ONLY and not config.use_eight_suspects))
		option.item_selected.connect(func(index: int) -> void:
			_command("room.suspect", {"suspect_id": String(SUSPECTS[index])}))
	else:
		var other_name := U.label(row, AssetRegistry.cards[suspect].display_name, 16, U.BRASS_LIGHT)
		other_name.custom_minimum_size.x = 190
	U.label(row, state, 15, color).custom_minimum_size.x = 110
