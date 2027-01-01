class_name IntroCutscene
extends ColorRect

signal cutscene_finished

const FADE_TIME := 0.4
const SEQUENCE := &"intro_sequence"
const CUTS := [10.0, 21.0, 32.0]
const Cast = preload("res://scripts/cutscenes/intro_cast.gd")
const Photography = preload("res://scripts/cutscenes/intro_photography.gd")
const Overlay = preload("res://scripts/cutscenes/intro_overlay.gd")

## Vazio quando a aplicação controla o menu e a sessão já instanciados.
@export_file("*.tscn") var next_scene_path := "res://scenes/main/menu_start.tscn"
@export_range(0.0, 0.15, 0.005) var shake_intensity := 0.035
@export var cutscene_player: AnimationPlayer
@export var cameras: Array[Camera3D]

@onready var _view: SubViewport = $Stage
@onready var _image: TextureRect = $Image
@onready var _cast: Cast = $Stage/Cast
@onready var _photography: Photography = $Stage/Photography
@onready var _overlay: Overlay = $Interface/Overlay
@onready var _fade: ColorRect = $Interface/Fade

var _closing := false
var _was_3d_disabled: bool
var _last_frame_usec := 0

# Trilhas de intro_sequence. A mesma amostra dirige os clipes, a câmera e a placa.
var elapsed := 0.0:
	set(value):
		elapsed = snappedf(value, 0.0001)
		var shot := CUTS.bsearch(elapsed, false)
		_cast.pose(elapsed)
		_photography.frame(cameras[shot], elapsed, shake_intensity, _cast.rico_on_floor())
		_overlay.set_time(elapsed)

var gate_angle := 66.0:
	set(value):
		gate_angle = value
		_cast.open_doors(value)


func _ready() -> void:
	# O mundo independente impede que a iluminação e a câmera afetem o tabuleiro.
	_was_3d_disabled = get_viewport().disable_3d
	get_viewport().disable_3d = true
	if not OS.has_feature("web") and not CaseUI.is_touch_device():
		_view.msaa_3d = Viewport.MSAA_2X
	_image.texture = _view.get_texture()
	resized.connect(_layout)
	_layout()
	_overlay.skip_requested.connect(skip)
	AudioManager.intro_active = true
	if not AudioManager.output_enabled:
		for channel: AudioStreamPlayer in $Som.get_children():
			channel.volume_linear = 0.0
	cutscene_player.animation_finished.connect(_finish.unbind(1), CONNECT_DEFERRED)
	if DisplayServer.get_name() != "headless" and Engine.get_write_movie_path().is_empty():
		# Prepare as malhas e os shaders sob a tela escura antes de disparar o som.
		elapsed = 0.0
		cutscene_player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		# O SubViewport e sua textura na interface são desenhados em etapas.
		for frame in 2:
			await RenderingServer.frame_post_draw
			if _closing or not is_inside_tree():
				return
		_last_frame_usec = Time.get_ticks_usec()
	cutscene_player.play(SEQUENCE)
	cutscene_player.advance(0)


func _process(_delta: float) -> void:
	if _last_frame_usec == 0 or _closing:
		return
	# O áudio continua avançando mesmo se o motor limitar o delta de um quadro lento.
	var now := Time.get_ticks_usec()
	var interval := (now - _last_frame_usec) / 1000000.0
	_last_frame_usec = now
	if not cutscene_player.is_playing():
		return
	if interval > 2.0:
		# Ao voltar de uma suspensão, retome os clipes na posição da imagem.
		cutscene_player.seek(cutscene_player.current_animation_position, true)
	elif interval > 0.25 and elapsed + interval < cutscene_player.current_animation_length:
		# Um quadro demorado não deve repetir passos nem atrasar o próximo corte.
		cutscene_player.seek(elapsed + interval, true)
	else:
		cutscene_player.advance(interval)


func _layout() -> void:
	if size.x <= 0 or size.y <= 0:
		return
	# Preserva a largura da tomada em retrato e limita a resolução do mundo 3D.
	# A interface continua na resolução nativa mesmo em telas de alta densidade.
	var ratio := clampf(size.aspect(), 0.83, 1.9)
	var width := minf(size.x, size.y * ratio)
	_image.size = Vector2(width, width / ratio)
	_image.position = (size - _image.size) * 0.5
	var limit := 1024.0 if CaseUI.is_touch_device() or OS.has_feature("web") else 1600.0
	var density := minf(limit / width, maxf(1.0, get_screen_transform().get_scale().x))
	_view.size = Vector2i((_image.size * density).round())


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		skip()


func skip() -> void:
	if _closing:
		return
	_closing = true
	# Congele o quadro e os disparos. stop() cortaria também as vozes em curso.
	cutscene_player.speed_scale = 0.0
	var fade := create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	fade.tween_property(_fade, "color:a", 1.0, FADE_TIME)
	for channel: AudioStreamPlayer in $Som.get_children():
		fade.tween_property(channel, "volume_linear", 0.0, FADE_TIME)
	fade.chain().tween_callback(_finish)


func _finish() -> void:
	# Uma reconexão pode já ter aberto uma partida no lugar da introdução.
	if not is_inside_tree():
		return
	_closing = true
	cutscene_player.stop(true)
	cutscene_finished.emit()
	if is_inside_tree() and not next_scene_path.is_empty():
		get_tree().change_scene_to_file(next_scene_path)


func _exit_tree() -> void:
	AudioManager.intro_active = false
	get_viewport().disable_3d = _was_3d_disabled
