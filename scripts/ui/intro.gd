extends ColorRect

signal completed

const U = preload("res://scripts/ui/case_ui.gd")
const MOVIE := "res://assets/video/introducao.ogv"

var _player := VideoStreamPlayer.new()
var _skip: Button
var _was_3d_disabled: bool


func _ready() -> void:
	color = Color("#07090e")
	U.fill(self)
	# O tabuleiro já está pronto. Evite renderizá-lo atrás do vídeo no celular.
	_was_3d_disabled = get_viewport().disable_3d
	get_viewport().disable_3d = true
	_player.expand = true
	_player.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_player)
	_skip = U.button(self, "Pular introdução", _finish, U.WALNUT,
			CaseIcons.texture(CaseIcons.Kind.ARROW_RIGHT), 16)
	_skip.icon_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_skip.custom_minimum_size.y = 46
	if ResourceLoader.exists(MOVIE):
		_player.stream = load(MOVIE) as VideoStream
	if not _player.stream:
		_finish.call_deferred()
		return
	_player.finished.connect(_finish, CONNECT_DEFERRED)
	_player.play()
	if not _player.is_playing():
		_finish.call_deferred()
		return
	resized.connect(_layout)
	_layout()


func _layout() -> void:
	var video := _player.get_video_texture().get_size()
	_player.size = video * minf(size.x / video.x, size.y / video.y)
	_player.position = (size - _player.size) * 0.5
	var safe := U.safe_rect(self)
	var portrait := size.y > size.x
	_skip.text = "Pular" if size.y < 510 else "Pular introdução"
	_skip.reset_size()
	_skip.position = safe.end - _skip.size
	if portrait:
		_skip.position.x = safe.get_center().x - _skip.size.x * 0.5
		_skip.position.y = minf(_skip.position.y, _player.get_rect().end.y + 32)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		_finish()


func _finish() -> void:
	# Uma partida retomada pode ter substituído a abertura antes do sinal de fim.
	if is_inside_tree():
		completed.emit()


func _exit_tree() -> void:
	get_viewport().disable_3d = _was_3d_disabled
