extends Node
# Teste de integração: cliente Godot real contra o servidor Node e dois jogadores automáticos.
# Execute com tests/run_multiplayer.sh.
const Phase = GameController.TurnPhase
@onready var app: InvestigationApp = $App
var failures := 0
var my_turns := 0
var resynced := false
var moved_by_touch := false
var reconnected_for_card := false
var last_action_frame := 0
var suggestion_modals := 0
var dice_animated := false
func check(condition: bool, detail: String) -> void:
	if not condition:
		failures += 1
		push_error(detail)
# Usa o relógio real: a rede não acompanha quadros simulados.
func until(condition: Callable, seconds := 20.0) -> bool:
	var deadline := Time.get_ticks_msec() + int(seconds * 1000.0)
	while not condition.call():
		await get_tree().process_frame
		if Time.get_ticks_msec() > deadline:
			return false
	return true
func frames(count: int) -> void:
	for i in range(count):
		await get_tree().process_frame
func press(prefix: String) -> bool:
	for button: Button in app.screen.find_children("*", "Button", true, false):
		if button.text.begins_with(prefix) and button.is_visible_in_tree() and not button.disabled:
			button.pressed.emit()
			return true
	return false
func hud() -> GameHud:
	var found := app.screen.find_children("*", "GameHud", true, false)
	return found[0] as GameHud if not found.is_empty() else null
func _ready() -> void:
	var url := "ws://127.0.0.1:3055/ws"
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--server="):
			url = argument.trim_prefix("--server=")
	var watchdog := get_tree().create_timer(260.0, true, false, true)
	watchdog.timeout.connect(func() -> void:
		push_error("Tempo esgotado.")
		get_tree().quit(1))
	await run(url)
	DirAccess.remove_absolute(NetClient.config_path)
	if failures == 0:
		print("Multiplayer aprovado.")
	get_tree().quit(0 if failures == 0 else 1)
func run(url: String) -> void:
	await frames(20)
	NetClient.config_path = "user://multiplayer_test.cfg"
	DirAccess.remove_absolute(NetClient.config_path)
	app.settings.config.set_value("settings", "reduce", true)
	app.open_lobby()
	await frames(3)
	var lobby := app.screen.get_child(0) as LobbyScreen
	check(lobby != null, "A tela de multiplayer não abriu.")
	if lobby == null:
		return
	lobby._url.text = url
	lobby._name.text = "Godot"
	lobby._connect()
	check(await until(NetClient.is_online), "Não conectou ao servidor.")
	await frames(3)
	check(lobby._view == LobbyScreen.View.ROOMS, "Deveria mostrar a lista de salas.")
	check(not NetClient.player_id.is_empty(), "Sem identificador de jogador.")
	check(press("Criar sala"), "Botão de criar sala.")
	check(await until(func() -> bool: return NetClient.in_room()), "Sala não criada.")
	await frames(3)
	check(lobby._view == LobbyScreen.View.ROOM and NetClient.is_host(), "Deveria estar na sala como anfitrião.")
	check(not NetClient.room.can_start, "Não pode iniciar sozinho.")
	check(await until(func() -> bool: return NetClient.room.get("can_start", false), 30.0), "Os bots não ficaram prontos: " + JSON.stringify(NetClient.room))
	await frames(3)
	check(NetClient.room.members.size() == 3, "Esperava 3 membros.")
	check(press("Iniciar partida"), "Botão de iniciar.")
	check(await until(func() -> bool: return hud() != null, 30.0), "A partida não começou.")
	await frames(10)
	var game := hud().world.game
	var state := game.state
	check(game.is_remote() and state.players.size() == 3, "Estado remoto.")
	check(state.envelope.is_empty(), "O envelope não deve chegar ao cliente.")
	var me := game.local_player()
	check(not me.hand.is_empty() and me.notepad != null, "Mão e bloco do jogador.")
	var hidden := 0
	for player: PlayerState in state.players:
		if player.index != me.index and player.hand.is_empty() and player.notepad == null:
			hidden += 1
	check(hidden == 2, "Mãos alheias devem ficar ocultas.")
	await play()
	await finish()
func play() -> void:
	var started := Time.get_ticks_msec()
	var frame := 0
	while Time.get_ticks_msec() - started < 200000:
		await get_tree().process_frame
		frame += 1
		var screen := hud()
		if screen == null:
			continue
		var game := screen.game
		dice_animated = dice_animated or (screen.tray.rolling and screen.tray.visible)
		if game.state.phase == Phase.GAME_OVER:
			return
		if screen.waiting or screen.world.busy or game.remote.awaiting or frame - last_action_frame < 12:
			continue
		if not resynced and game.is_local_turn() and game.state.phase == Phase.SELECTING_MOVE \
				and game.remote.pending_events() == 0:
			await resync(screen)
			continue
		if not reconnected_for_card and game.state.phase == Phase.REFUTATION_WAITING \
				and game.state.pending.refuter_index == game.remote.my_index and screen.locked:
			reconnected_for_card = true
			var options := game.matching_cards(game.remote.my_index)
			await resync(screen, true)
			var resumed := hud()
			check(await until(func() -> bool: return resumed.locked and not resumed.world.busy), "Contestação não reabriu.")
			check(resumed.game.matching_cards(resumed.game.remote.my_index) == options, "Cartas diferentes após a queda.")
			check(resumed.overlay.find_children("*", "TextureButton", true, false).size() == options.size(), "Opções de contestação ausentes.")
			print("Contestação retomada após queda do WebSocket.")
			continue
		# Como uma pessoa: age sobre a janela que estiver aberta, mesmo com eventos ainda na fila.
		if _modal(screen):
			last_action_frame = frame
			continue
		if not game.is_local_turn() or game.remote.pending_events() > 0:
			continue
		var actions := game.available_actions()
		match game.state.phase:
			Phase.TURN_START:
				last_action_frame = frame
				screen._execute(game.roll_dice if actions.can_roll else game.end_turn)
			Phase.SELECTING_MOVE:
				if not screen.highlights.visible:
					continue
				last_action_frame = frame
				var targets := game.movement_targets()
				var rooms: Array = targets.room_entries.keys()
				if not moved_by_touch and not targets.corridor_paths.is_empty():
					var cell: Vector2i = targets.corridor_paths.keys()[0]
					var tap := InputEventScreenTouch.new()
					tap.index = 31
					tap.position = screen.world.rig.camera.unproject_position(BoardLayout.grid_to_world(cell))
					tap.pressed = true
					screen._unhandled_input(tap)
					tap.pressed = false
					screen._unhandled_input(tap)
					check(screen._pending_move == cell and not game.remote.awaiting, "Prévia após retomar.")
					check(press("Confirmar movimento"), "Confirmação por toque.")
					check(await until(func() -> bool: return game.state.phase == Phase.ACCUSATION_PHASE), "Servidor não confirmou o movimento.")
					check(game.state.cell() == cell, "Posição confirmada diferente do destino.")
					moved_by_touch = true
				elif not rooms.is_empty():
					screen._execute(game.move_to.bind(rooms[0]))
				else:
					var cells: Array = targets.corridor_paths.keys()
					screen._execute(game.move_to.bind(cells[cells.size() / 2]))
			Phase.ACCUSATION_PHASE:
				last_action_frame = frame
				if my_turns >= 3 and not game.local_player().eliminated:
					screen._execute(game.accuse.bind(&"srta_rosa", &"faca", &"cozinha"))
				elif not game.local_player().eliminated:
					screen._execute(game.end_turn)
func _modal(screen: GameHud) -> bool:
	var game := screen.game
	for modal: SuggestionModal in screen.overlay.find_children("*", "SuggestionModal", true, false):
		suggestion_modals += 1
		# O palpite deste turno já foi aceito pelo servidor: a janela não pode voltar.
		var last: SuggestionRecord = game.state.history.back() if not game.state.history.is_empty() else null
		var pending := game.state.pending
		check(not (last and last.turn_number == game.state.turn_number and last.suggester_index == game.remote.my_index)
				and not (pending and pending.suggester_index == game.remote.my_index),
				"A janela de palpite reabriu depois de o palpite ser enviado (turno %d)." % game.state.turn_number)
		var room := game.state.room()
		var suspects := [&"dra_verde", &"dona_branca", &"srta_rosa"]
		var weapons := [&"corda", &"punhal", &"veneno"]
		# Varia a cada janela: repetir o palpite anterior é recusado pela regra da partida.
		var ids: Array[StringName] = [suspects[suggestion_modals % 3], weapons[(suggestion_modals / 3) % 3], room]
		my_turns += 1
		modal.submitted.emit(ids)
		return true
	for modal: RefutationModal in screen.overlay.find_children("*", "RefutationModal", true, false):
		for button: TextureButton in modal.find_children("*", "TextureButton", true, false):
			button.pressed.emit()
			return true
		for button: Button in modal.find_children("*", "Button", true, false):
			if button.text.begins_with("Registrar"):
				button.pressed.emit()
				return true
	for button: Button in screen.overlay.find_children("*", "Button", true, false):
		if button.text == "Continuar":
			button.pressed.emit()
			return true
	return false
func resync(screen: GameHud, disconnect := false) -> void:
	var game := screen.game
	var me := game.local_player()
	me.notepad.cycle_mark(&"cachimbo", (me.index + 1) % game.state.players.size())
	var marks := me.notepad.marks.duplicate(true)
	var before := {
		"cells": game.state.pawn_cells.duplicate(), "rooms": game.state.pawn_rooms.duplicate(),
		"weapons": game.state.weapons.duplicate(), "turn": game.state.current_index,
		"history": game.state.history.size(), "hand": game.local_player().hand.duplicate(),
		"phase": game.state.phase,
	}
	var old_id := screen.get_instance_id()
	if disconnect:
		NetClient._socket.close()
		check(await until(NetClient.is_reconnecting, 4.0), "A queda não disparou a reconexão.")
	else:
		resynced = true
		NetClient.notification(NOTIFICATION_APPLICATION_RESUMED)
	check(await until(func() -> bool: return is_instance_valid(app._recovery) and app._recovery.is_inside_tree(), 3.0),
			"Sem indicação de retomada.")
	check(await until(func() -> bool: return hud() != null and hud().get_instance_id() != old_id, 10.0), "A retomada não reconstruiu a tela.")
	await frames(15)
	var fresh := hud().game
	check(fresh.local_player().hand == before.hand, "Mão diverge.")
	check(fresh.local_player().notepad != null, "Bloco ausente após retomar.")
	check(fresh.local_player().notepad.marks == marks, "Anotações perdidas ao retomar.")
	check(fresh.state.pawn_cells == before.cells, "Peões divergem após ressincronizar.")
	check(fresh.state.pawn_rooms == before.rooms, "Peões em salas divergem.")
	check(fresh.state.weapons == before.weapons, "Armas divergem.")
	check(fresh.state.current_index == before.turn, "Jogador da vez diverge.")
	check(fresh.state.history.size() == before.history, "Histórico diverge.")
	check(fresh.local_player().hand == before.hand, "Mão diverge.")
	check(fresh.state.phase == before.phase, "Fase diverge: %d -> %d" % [before.phase, fresh.state.phase])
	print("Retomada conferida no turno %d." % fresh.state.turn_number)
func finish() -> void:
	var screen := hud()
	check(screen != null and screen.game.state.phase == Phase.GAME_OVER, "A partida não terminou.")
	if screen == null:
		return
	var game := screen.game
	check(not game.state.envelope.is_empty(), "O envelope deveria ser revelado no fim.")
	check(suggestion_modals > 0, "Nenhum palpite foi feito pela interface.")
	check(dice_animated, "A bandeja de dados não animou nenhuma jogada.")
	check(resynced and moved_by_touch, "Movimento por toque após retomar a partida.")
	# Uma acusação errada final mostra o aviso de eliminação antes da revelação.
	check(await until(func() -> bool:
		if not screen._finished:
			_modal(screen)
		return screen._finished and screen.hud.get_child_count() > 0, 30.0), "Tela final.")
	check(await until(func() -> bool: return NetClient.room.get("status", "") == "waiting", 10.0), "A sala deveria voltar a esperar.")
	check(press("Voltar à sala"), "Botão de voltar à sala.")
	await frames(5)
	var lobby := app.screen.get_child(0) as LobbyScreen
	check(lobby != null and lobby._view == LobbyScreen.View.ROOM, "Deveria voltar à sala de espera.")
	check(press("Sair da sala"), "Botão de sair da sala.")
	check(await until(func() -> bool: return not NetClient.in_room(), 10.0), "Não saiu da sala.")
