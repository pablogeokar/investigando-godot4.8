extends Node

@onready var world: BoardWorld = $World
var failures := 0
var events: Array[String] = []
var capture := ""


func check(ok: bool, detail: String) -> void:
	if not ok:
		failures += 1
		push_error(detail)


func cue(id: String, bus: String, gain: float) -> void:
	events.append(id)
	check(gain > 0 and gain <= 1.0, "Ganho inválido.")
	if id == "tick":
		check(bus == "Ambience", "Relógio fora do ambiente.")
	elif id in ["victory", "unsolved", "sting"]:
		check(bus == "Music", "Desfecho fora da música.")
	else:
		check(bus == "SFX", "Efeito fora do barramento.")


func shot(id: String) -> void:
	if capture.is_empty() or DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	check(image.save_png(capture.path_join(id + ".png")) == OK, "Falha ao capturar a cena.")


func visit(id: StringName) -> void:
	for door: Door3D in world.board.doors.values():
		if door.room_id != id:
			continue
		door.highlight(true)
		check(door.halo.visible, "Brilho da porta.")
		door.highlight(false)
		world.visit_door(door)
		await world.presentation_finished
		var room := world.transitions.active
		check(room.get_node("Lighting/Dust").emitting, "Poeira interna.")
		check(room.find_children("*", "Light3D", true, false).filter(
			func(light: Light3D) -> bool: return light.shadow_enabled).size() <= 8, "Sombras em excesso.")
		await get_tree().create_timer(0.6).timeout
		await shot(id)
		return
	check(false, "Porta não encontrada.")


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--captures="):
			capture = arg.trim_prefix("--captures=")
	world.animation_speed = 3.0
	AudioManager.output_enabled = true
	AudioManager.cue_played.connect(cue)
	for bus: String in AudioManager.CHANNELS:
		var index := AudioServer.get_bus_index(bus)
		check(index >= 0, "Barramento ausente.")
		AudioManager.volume(bus, 0)
		check(AudioServer.is_bus_mute(index), "Silenciamento.")
		AudioManager.volume(bus, 0.72)
		check(not AudioServer.is_bus_mute(index), "Volume.")
	var clips := AudioManager.TRACKS + AudioManager.EFFECTS
	for id: String in clips:
		var stream := load("res://assets/audio/%s.ogg" % id) as AudioStreamOggVorbis
		check(stream.get_length() > 0.1 and stream.loop == (id in AudioManager.TRACKS), "Clipe " + id)
	AudioManager.start()
	await get_tree().create_timer(0.75).timeout
	check(AudioManager.layers.noir.playing and AudioManager.layers.rain.playing, "Trilha e chuva.")
	check(world.board.get_node("Dust").emitting, "Poeira da mansão.")
	await shot("mansao")
	AudioManager.accusation(true)
	await get_tree().create_timer(0.86).timeout
	check(not AudioManager.layers.noir.playing and AudioManager.layers.tension.playing, "Tensão.")
	AudioManager.accusation(false)
	await visit(&"hall_central")
	check("tick" in events and AudioManager.layers.water.playing, "Relógio e fonte do Hall.")
	await world.return_to_board()
	var ticks := events.count("tick")
	await visit(&"biblioteca")
	check(world.transitions.active.find_child("Embers", true, false) != null, "Brasas.")
	check(AudioManager.layers.hearth.playing and not AudioManager.layers.water.playing, "Lareira.")
	await world.return_to_board()
	await visit(&"jardim_de_inverno")
	check(world.transitions.active.hatch.has_node("Sparks"), "Partículas do alçapão.")
	await world.visit_passage()
	check(world.transitions.active.room_id == &"escritorio" and "passage" in events, "Travessia.")
	check(events.count("tick") == ticks and not AudioManager.layers.water.playing, "Ambiente antigo ativo.")
	await world.return_to_board()
	for id: StringName in [&"biblioteca", &"hall_central", &"adega", &"jardim_de_inverno"]:
		AudioManager.step(id)
		await get_tree().create_timer(0.35).timeout
	for effect: String in ["wood", "marble", "stone", "grass", "latch", "hinge", "whoosh"]:
		check(effect in events, "Efeito ausente " + effect)
	AudioManager.ending(true)
	await get_tree().create_timer(0.84).timeout
	check(not AudioManager.layers.noir.playing and "victory" in events, "Vitória.")
	AudioManager.ending(false)
	check("unsolved" in events, "Caso sem solução.")
	AudioManager.stop()
	# O driver Dummy processa em tempo real mesmo com --fixed-fps.
	var until := Time.get_ticks_msec() + 240
	while Time.get_ticks_msec() < until:
		OS.delay_msec(8)
		await get_tree().process_frame
	if failures == 0:
		print("Fase 6 aprovada. %d clipes, 4 canais, 4 pisos, trilha adaptativa, ambientes e partículas." % clips.size())
	get_tree().quit(int(failures > 0))
