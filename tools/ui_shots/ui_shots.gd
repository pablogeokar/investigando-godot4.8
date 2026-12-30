extends Node
# Capturas de tela para revisar a interface em vários tamanhos.
# Uso: godot tools/ui_shots/ui_shots.tscn -- --size=390x844 --out=/tmp/shots
const Phase = GameController.TurnPhase
@onready var app: InvestigationApp = $App
var out := "/tmp/shots"
var tag := ""
func _ready() -> void:
	var size := Vector2i(390, 844)
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--size="):
			var parts := argument.trim_prefix("--size=").split("x")
			size = Vector2i(int(parts[0]), int(parts[1]))
		elif argument.begins_with("--out="):
			out = argument.trim_prefix("--out=")
	tag = "%dx%d" % [size.x, size.y]
	DirAccess.make_dir_recursive_absolute(out)
	var scale := DisplayServer.screen_get_scale()
	get_window().size = Vector2i(Vector2(size) * scale)
	await frames(30)
	await shot("01_splash")
	print("VIEWPORT ", get_viewport().get_visible_rect().size, " factor ", get_window().content_scale_factor)
	app.menu()
	await frames(20)
	await shot("02_menu")
	(app.screen.get_child(0) as InvestigationMenu)._help(1)
	await frames(10)
	await shot("03_help")
	app.setup()
	await frames(10)
	await shot("04_setup")
	app.open_lobby()
	await frames(10)
	await shot("05_lobby_connect")
	var lobby := app.screen.get_child(0) as LobbyScreen
	NetClient.player_id = "a"
	NetClient.player_name = "Mariana"
	lobby._rooms = [{"name": "Sala de Pablo", "host_name": "Pablo", "players": 2, "max_players": 8, "code": "ABCDE",
			"config": {"use_eight_suspects": true}}, {"name": "Mansão", "host_name": "Claudia", "players": 5,
			"max_players": 6, "code": "QWERT", "config": {"use_eight_suspects": false}}]
	lobby._show_rooms()
	lobby._fill_rooms()
	await frames(10)
	await shot("06_lobby_rooms")
	NetClient.room = {"name": "Sala de Mariana", "code": "K7P2Q", "host_id": "a", "members": [
			{"player_id": "a", "name": "Mariana", "suspect_id": "srta_rosa", "ready": true, "is_host": true, "connected": true},
			{"player_id": "b", "name": "Pablo", "suspect_id": "coronel_brandao", "ready": true, "is_host": false, "connected": true},
			{"player_id": "c", "name": "Claudia", "suspect_id": "dona_branca", "ready": false, "is_host": false, "connected": false}],
			"max_players": 8, "min_players": 3, "ready_count": 2, "can_start": false, "status": "waiting",
			"config": {"dice_count": 2, "use_eight_suspects": true, "allow_stay_if_summoned": true,
			"require_hall_for_accusation": false, "auto_mark_notepad": true, "prevent_repeat_suggestion": true, "rosa_starts": false}}
	lobby._show_room()
	await frames(10)
	await shot("07_lobby_room")
	NetClient.room = {}
	# Partida local: Mariana (humana, Srta. Rosa) começa.
	var config := MatchConfig.new()
	config.seed_value = 7
	config.rosa_starts = true
	for entry: Array in [["Mariana", &"srta_rosa", false], ["Pablo", &"coronel_brandao", true], ["Claudia", &"dona_branca", true]]:
		var player := PlayerSetup.new()
		player.name = entry[0]
		player.suspect_id = entry[1]
		player.is_ai = entry[2]
		config.players.append(player)
	app.start_match(config)
	var hud := await wait_hud()
	await settle(hud)
	await shot("08_hud_turn")
	hud._toggle_hand()
	await frames(60)
	await shot("09_hud_hand")
	hud._toggle_hand()
	hud._open_notes(hud.game.state.active())
	await frames(10)
	await shot("10_notepad")
	hud._close_drawer()
	hud._history()
	await frames(10)
	await shot("11_history")
	hud._close_drawer()
	hud._pause()
	await frames(10)
	await shot("12_pause")
	hud._dismiss()
	await frames(5)
	hud._execute(hud.game.roll_dice)
	var deadline := Time.get_ticks_msec() + 15000
	while hud.game.state.phase != Phase.SELECTING_MOVE and Time.get_ticks_msec() < deadline:
		await frames(1)
	await frames(5)
	await shot("13_dice")
	await settle(hud)
	await shot("14_move")
	var entries: Array = hud.game.movement_targets().get("room_entries", {}).keys()
	if not entries.is_empty():
		hud._execute(hud.game.move_to.bind(entries[0]))
		deadline = Time.get_ticks_msec() + 20000
		while hud.overlay.find_children("*", "SuggestionModal", true, false).is_empty() and Time.get_ticks_msec() < deadline:
			await frames(1)
		await frames(20)
		await shot("15_suggestion")
		hud._dismiss()
		await frames(5)
		await shot("15b_room")
	if hud.game.available_actions().can_accuse or hud.game.state.phase == Phase.SUGGESTION_PHASE:
		hud._guess(true)
		await frames(10)
		await shot("16_accusation")
		var choice: SuggestionModal = hud.overlay.get_child(0)
		choice._confirm()
		await frames(10)
		await shot("16b_review")
		hud._dismiss()
	var modal := RefutationModal.new()
	hud.overlay.add_child(modal)
	var record := SuggestionRecord.new()
	record.suspect_id = &"dra_verde"
	record.weapon_id = &"corda"
	record.room_id = &"cozinha"
	var cards: Array[StringName] = [&"dra_verde", &"corda", &"cozinha"]
	modal.choose(record, cards, func(_id: StringName) -> void: pass)
	await frames(10)
	await shot("17_refute")
	modal.queue_free()
	var curtain := PrivacyCurtain.new()
	hud.overlay.add_child(curtain)
	curtain.cover(hud.game.state.players[0], func() -> void: pass)
	await frames(10)
	await shot("18_curtain")
	curtain.queue_free()
	var reveal := RefutationModal.new()
	hud.overlay.add_child(reveal)
	record.shown_card_id = &"corda"
	reveal.reveal(record, "Maria Clara de Almeida", func() -> void: pass)
	await frames(32)
	await shot("19_reveal")
	reveal.queue_free()
	hud._preferences()
	await frames(10)
	await shot("20_settings")
	AudioManager.stop()
	await frames(24)
	get_tree().quit()
func wait_hud() -> GameHud:
	var deadline := Time.get_ticks_msec() + 15000
	while Time.get_ticks_msec() < deadline:
		await frames(1)
		var found := app.screen.find_children("*", "GameHud", true, false)
		if not found.is_empty():
			return found[0]
	return null
func settle(hud: GameHud) -> void:
	var deadline := Time.get_ticks_msec() + 12000
	await frames(10)
	while (hud.world.busy or hud.waiting) and Time.get_ticks_msec() < deadline:
		await frames(1)
	await frames(30)
func frames(count: int) -> void:
	for i in range(count):
		await get_tree().process_frame
func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s_%s.png" % [out, tag, name])
