extends Node

signal cue_played(cue: String, bus: String, gain: float)

const CHANNELS := ["Master", "Music", "Ambience", "SFX"]
const TRACKS := ["noir", "tension", "rain", "hearth", "water"]
const EFFECTS := ["latch", "hinge", "passage", "whoosh", "wood", "stone", "marble", "grass",
		"dice", "paper", "flip", "tick", "sting", "victory", "unsolved"]
const FIRE_ROOMS := [&"biblioteca", &"sala_de_jantar", &"sala_de_musica", &"quarto_principal"]
const WATER_ROOMS := [&"hall_central", &"jardim_de_inverno", &"area_da_piscina"]
var _sounds: Dictionary[String, AudioStream] = {}
var layers: Dictionary[String, AudioStreamPlayer] = {}
var targets: Dictionary[String, float] = {}
var _voices: Array[AudioStreamPlayer] = []
var _next_voice := 0
var _music_cue := AudioStreamPlayer.new()
var _room := &""
var _tick := 0.0
var _tock := false
var _started := false
var output_enabled := DisplayServer.get_name() != "headless"
var intro_active := false
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	for channel: String in CHANNELS:
		if AudioServer.get_bus_index(channel) == -1:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, channel)
	for id: String in TRACKS + EFFECTS:
		_sounds[id] = load("res://assets/audio/%s.ogg" % id)
	for id: String in ["click", "stamp", "pencil"]:
		_sounds[id] = _sample(id)
	for id: String in TRACKS:
		var layer := AudioStreamPlayer.new()
		add_child(layer)
		layer.bus = "Music" if id in ["noir", "tension"] else "Ambience"
		layer.stream = _sounds[id]
		layer.volume_linear = 0
		targets[id] = 0
		layers[id] = layer
	add_child(_music_cue)
	_music_cue.bus = "Music"
	for i in range(12):
		var voice := AudioStreamPlayer.new()
		add_child(voice)
		_voices.append(voice)
	get_tree().node_added.connect(_bind)
	set_process(false)


func _bind(node: Node) -> void:
	if node is BaseButton and not node.button_down.is_connected(play.bind("click")):
		node.button_down.connect(play.bind("click"))


func volume(channel: String, linear: float) -> void:
	if channel not in CHANNELS:
		return
	var index := AudioServer.get_bus_index(channel)
	AudioServer.set_bus_volume_db(index, linear_to_db(clampf(linear, 0.0001, 1.0)))
	AudioServer.set_bus_mute(index, linear <= 0.0)


func start() -> void:
	_started = true
	set_process(true)
	_music_cue.stop()
	accusation(false)
	location(&"")


func stop() -> void:
	set_process(false)
	_started = false
	for layer: AudioStreamPlayer in layers.values():
		layer.stop()
		layer.volume_linear = 0
	for voice: AudioStreamPlayer in _voices:
		voice.stop()
	_music_cue.stop()


func quit() -> void:
	stop()
	# O servidor de áudio libera os decodificadores após processar os buffers pendentes.
	await get_tree().create_timer(0.2, true, false, true).timeout
	get_tree().quit()


func accusation(active: bool) -> void:
	targets.noir = 0.0 if active else 0.29
	targets.tension = 0.37 if active else 0.0


func ending(won: bool) -> void:
	targets.noir = 0
	targets.tension = 0
	play("victory" if won else "unsolved", 0.46)


func location(id: StringName) -> void:
	_room = id
	_tick = 0.8
	targets.rain = 0.14 if id == &"" else 0.05
	targets.hearth = 0.21 if id in FIRE_ROOMS else 0.045 if id == &"" else 0.0
	targets.water = 0.15 if id in WATER_ROOMS else 0.0


func _process(delta: float) -> void:
	for id: String in layers:
		var layer := layers[id]
		# Preserve os alvos da partida para retomá-los mesmo se uma reconexão cortar a cena.
		var goal := 0.0 if intro_active else targets[id]
		if output_enabled and goal > 0 and not layer.playing:
			layer.play()
		if layer.playing:
			layer.volume_linear = move_toward(layer.volume_linear, goal, delta * (1.7 if intro_active else 0.52))
			if goal == 0 and layer.volume_linear < 0.0001:
				layer.stop()
	if _room == &"hall_central":
		_tick -= delta
		if _tick <= 0:
			_tick += 1.0
			_tock = not _tock
			play("tick", 0.11, 0.73 if _tock else 0.93)


func play(sound: String, strength: float = 0.65, pitch := 1.0) -> void:
	if not _sounds.has(sound) or strength <= 0:
		return
	var voice: AudioStreamPlayer
	if sound in ["victory", "unsolved", "sting"]:
		voice = _music_cue
	else:
		# Em rajadas, substitua o efeito mais antigo se todas as vozes estiverem ocupadas.
		for i in range(_voices.size()):
			if not _voices[_next_voice].playing:
				break
			_next_voice = (_next_voice + 1) % _voices.size()
		voice = _voices[_next_voice]
		_next_voice = (_next_voice + 1) % _voices.size()
		voice.bus = "Ambience" if sound == "tick" else "SFX"
	voice.stream = _sounds[sound]
	voice.pitch_scale = pitch
	voice.volume_linear = clampf(strength, 0, 1)
	cue_played.emit(sound, voice.bus, voice.volume_linear)
	if _started and output_enabled:
		voice.play()


func door(secret: bool) -> void:
	if secret:
		play("passage", 0.55)
	else:
		play("latch", 0.32)
		play("hinge", 0.118, _rng.randf_range(0.72, 0.95))


func step(room: StringName = &"") -> void:
	var material := "wood"
	match room:
		&"", &"hall_central", &"area_da_piscina", &"cozinha", &"salao_de_festas":
			material = "marble"
		&"adega":
			material = "stone"
		&"jardim_de_inverno":
			material = "grass"
	play(material, 0.31, _rng.randf_range(0.9, 1.08))


func _sample(kind: String) -> AudioStreamWAV:
	var clip := AudioStreamWAV.new()
	clip.mix_rate = 22050
	clip.format = AudioStreamWAV.FORMAT_16_BITS
	var data := PackedByteArray()
	var length := 4200 if kind == "stamp" else 2100
	data.resize(2 * length)
	var noise := RandomNumberGenerator.new()
	noise.seed = 18
	var low := 0.0
	for i: int in range(length):
		var t := float(i) / length
		var raw := noise.randf_range(-1, 1)
		low = lerpf(low, raw, 0.26)
		var sample := low * exp(-t * 19.0)
		match kind:
			"stamp": sample = 2.4 * low * exp(-t * 8.0) + 0.35 * sin(t * 120) * exp(-t * 10.0)
			"pencil": sample = (raw - low) * 0.23 * sin(PI * t)
		data.encode_s16(i * 2, int(clampf(sample, -1, 1) * 29000))
	clip.data = data
	return clip
