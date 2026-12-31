extends Node
# Cliente WebSocket do servidor multiplayer (autoload "NetClient").
# Protocolo: JSON em frames de texto. Veja server/README.md.
signal status_changed(status: int)
signal hello_received(player: Dictionary)
signal rooms_updated(rooms: Array)
signal room_updated(room: Dictionary)
signal left_room(reason: String)
signal match_started(message: Dictionary)
signal match_resumed(message: Dictionary)
signal sync_started
signal match_unavailable
signal game_event(event_name: String, data: Dictionary, seq: int)
signal server_error(code: String, message: String)
enum Status { OFFLINE, CONNECTING, AUTHENTICATING, ONLINE }
const ONLINE_URL := "wss://investigando.onrender.com/ws"
const LOCAL_HOST := "127.0.0.1:3000"
const PREFERENCES_FILE := "user://preferences.cfg"
const PING_MS := 15000
const RESPONSE_MS := 12000
const CONNECT_MS := 20000
const RECONNECT_DELAY := 2.0
const REPLACED_CODE := 4000
var config_path := "user://multiplayer.cfg"
var server_url := ONLINE_URL
var player_name := ""
var player_id := ""
var status := Status.OFFLINE
var room: Dictionary = {}
var in_match := false
var last_error := ""
var _socket: WebSocketPeer
var _token := ""
var _next_id := 1
var _callbacks: Dictionary = {}
var _wants_connection := false
var _last_packet := 0
var _last_ping := 0
var _connect_deadline := 0
var _sync_deadline := 0
var _action_deadline := 0
var _action_id := 0
var _resume_pending := false
var _reconnect_timer := -1.0
var _ever_online := false
var _attempts := 0
func _ready() -> void:
	set_process(false)
	server_url = default_url()
	var config := ConfigFile.new()
	if config.load(config_path) == OK:
		player_name = config.get_value("server", "name", "")
# Modo debug (Configurações): usa o servidor local; caso contrário, o online.
static func debug_mode() -> bool:
	var prefs := ConfigFile.new()
	if prefs.load(PREFERENCES_FILE) != OK:
		return false
	return prefs.get_value("settings", "debug", false)
# Aceita "192.168.0.10", "192.168.0.10:3000" ou uma URL ws:// completa.
static func normalize_local_host(value: String) -> String:
	var host := value.strip_edges()
	for prefix: String in ["ws://", "wss://", "http://", "https://"]:
		if host.begins_with(prefix):
			host = host.trim_prefix(prefix)
	host = host.get_slice("/", 0)
	if host.is_empty():
		return LOCAL_HOST
	if not ":" in host:
		host += ":3000"
	return host
static func local_host() -> String:
	var prefs := ConfigFile.new()
	prefs.load(PREFERENCES_FILE)
	return normalize_local_host(str(prefs.get_value("settings", "debug_host", LOCAL_HOST)))
static func default_url() -> String:
	return "ws://%s/ws" % local_host() if debug_mode() else ONLINE_URL
func apply_default_url() -> void:
	if status == Status.OFFLINE:
		server_url = default_url()
func is_online() -> bool:
	return status == Status.ONLINE
func is_reconnecting() -> bool:
	return _wants_connection and status != Status.ONLINE
func syncing() -> bool:
	return _sync_deadline > 0


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_RESUMED and in_match:
		_resume_pending = true


func request_sync() -> void:
	if not is_online() or syncing() or not (in_match or room.get("status") == "playing"):
		return
	# Não repita uma ação sem confirmação. O retrato já inclui as ações aceitas.
	_sync_deadline = Time.get_ticks_msec() + RESPONSE_MS
	sync_started.emit()
	send("match.sync")


func in_room() -> bool:
	return not room.is_empty()
func is_host() -> bool:
	return in_room() and room.get("host_id", "") == player_id
func _token_key() -> String:
	return "token_" + server_url.md5_text()
func _save() -> void:
	var config := ConfigFile.new()
	config.load(config_path)
	config.set_value("server", "url", server_url)
	config.set_value("server", "name", player_name)
	if not _token.is_empty():
		config.set_value("tokens", _token_key(), _token)
	config.save(config_path)
func connect_to_server(url: String, display_name: String) -> String:
	url = url.strip_edges()
	display_name = display_name.strip_edges()
	if not (url.begins_with("ws://") or url.begins_with("wss://")):
		return "O endereço deve começar com ws:// ou wss://."
	if display_name.is_empty() or display_name.length() > 22:
		return "Informe um nome de 1 a 22 caracteres."
	if status != Status.OFFLINE:
		disconnect_from_server()
	server_url = url
	player_name = display_name
	var config := ConfigFile.new()
	config.load(config_path)
	_token = config.get_value("tokens", _token_key(), "")
	_save()
	_wants_connection = true
	_ever_online = false
	_attempts = 0
	last_error = ""
	_open()
	return ""
func disconnect_from_server() -> void:
	_wants_connection = false
	_reconnect_timer = -1.0
	if _socket:
		_socket.close(1000, "bye")
	_closed("")
func _open() -> void:
	_connect_deadline = Time.get_ticks_msec() + CONNECT_MS
	_socket = WebSocketPeer.new()
	_socket.inbound_buffer_size = 262144
	_socket.outbound_buffer_size = 65536
	_socket.max_queued_packets = 512
	var error := _socket.connect_to_url(server_url)
	if error != OK:
		_closed("Não foi possível conectar (erro %d)." % error)
		return
	_set_status(Status.CONNECTING)
	set_process(true)
func _set_status(value: int) -> void:
	if status != value:
		status = value
		status_changed.emit(status)
func _process(delta: float) -> void:
	if _socket:
		_socket.poll()
		var now := Time.get_ticks_msec()
		match _socket.get_ready_state():
			WebSocketPeer.STATE_OPEN:
				if status == Status.CONNECTING:
					_set_status(Status.AUTHENTICATING)
					_connect_deadline = now + RESPONSE_MS
					send("auth", {"name": player_name, "token": _token} if not _token.is_empty() else {"name": player_name})
				while _socket and _socket.get_available_packet_count() > 0:
					_last_packet = now
					_receive(_socket.get_packet().get_string_from_utf8())
				if not _socket:
					return
				if not is_online():
					if now >= _connect_deadline:
						_timeout()
					return
				if (syncing() and now >= _sync_deadline) or now - _last_packet > PING_MS + RESPONSE_MS:
					_timeout()
					return
				if _resume_pending or (_action_deadline > 0 and now >= _action_deadline):
					_resume_pending = false
					_action_deadline = 0
					request_sync()
				if now - _last_ping >= PING_MS:
					_last_ping = now
					send("ping")
			WebSocketPeer.STATE_CLOSED:
				var code := _socket.get_close_code()
				_closed("Conexão encerrada." if code != REPLACED_CODE else "Você entrou em outro lugar.", code == REPLACED_CODE)
			_:
				if now >= _connect_deadline:
					_timeout()
	elif _reconnect_timer >= 0.0:
		_reconnect_timer -= delta
		if _reconnect_timer <= 0.0:
			_reconnect_timer = -1.0
			_open()
	else:
		set_process(false)
func _timeout() -> void:
	if _socket:
		_socket.close()
	_closed("O servidor não respondeu. Verifique a conexão e tente novamente.")
func _clear_action() -> void:
	_callbacks.erase(_action_id)
	_action_id = 0
	_action_deadline = 0
func _closed(reason: String, final := false) -> void:
	_socket = null
	_sync_deadline = 0
	_clear_action()
	_resume_pending = false
	var was_playing := in_match
	for id: int in _callbacks.keys():
		var callback: Callable = _callbacks[id]
		_callbacks.erase(id)
		if callback.is_valid():
			callback.call(false, {"code": "disconnected", "message": "Conexão perdida."})
	if not reason.is_empty():
		last_error = reason
	if final:
		_wants_connection = false
	if _wants_connection:
		_schedule_reconnect()
	else:
		room = {}
		in_match = false
		set_process(false)
	_set_status(Status.OFFLINE)
	if was_playing and not in_match and not reason.is_empty():
		match_unavailable.emit()
func _schedule_reconnect() -> void:
	_attempts += 1
	# A primeira tentativa falha de forma definitiva. Depois de conectado, tenta voltar algumas vezes.
	if not _ever_online or _attempts > 15:
		_wants_connection = false
		room = {}
		in_match = false
		set_process(false)
		return
	if _wants_connection:
		_reconnect_timer = RECONNECT_DELAY
		set_process(true)
func send(type: String, fields: Dictionary = {}, callback: Callable = Callable()) -> void:
	if not _socket or _socket.get_ready_state() != WebSocketPeer.STATE_OPEN:
		if callback.is_valid():
			callback.call(false, {"code": "offline", "message": "Sem conexão com o servidor."})
		return
	var message := fields.duplicate()
	message["type"] = type
	if callback.is_valid():
		message["id"] = _next_id
		_callbacks[_next_id] = callback
		_next_id += 1
		if type.begins_with("game."):
			_action_id = message.id
			_action_deadline = Time.get_ticks_msec() + RESPONSE_MS
	if _socket.send_text(JSON.stringify(message)) != OK:
		_timeout()
func _receive(text: String) -> void:
	var parsed: Variant = JSON.parse_string(text)
	if not parsed is Dictionary:
		return
	var message: Dictionary = parsed
	var type: String = message.get("type", "")
	if message.has("id") and type in ["ok", "error", "hello"]:
		var key := int(message.id)
		if _callbacks.has(key):
			var callback: Callable = _callbacks[key]
			if key == _action_id:
				_clear_action()
			else:
				_callbacks.erase(key)
			# A tela que fez o pedido pode já ter sido fechada.
			if callback.is_valid():
				callback.call(type != "error", message)
	match type:
		"hello":
			player_id = message.player.id
			player_name = message.player.name
			if message.has("token"):
				_token = message.token
			_save()
			last_error = ""
			_last_ping = Time.get_ticks_msec()
			_ever_online = true
			room = message.get("room") if message.get("room") is Dictionary else {}
			var was_playing := in_match
			in_match = room.get("status") == "playing"
			if in_match:
				# O servidor envia match_resumed logo após o hello.
				_sync_deadline = Time.get_ticks_msec() + RESPONSE_MS
			else:
				_attempts = 0
			_set_status(Status.ONLINE)
			hello_received.emit(message.player)
			if not room.is_empty():
				room_updated.emit(room)
			if was_playing and not in_match:
				match_unavailable.emit()
		"rooms":
			rooms_updated.emit(message.rooms)
		"room_state":
			room = message.room
			room_updated.emit(room)
		"left_room":
			_sync_deadline = 0
			_clear_action()
			room = {}
			in_match = false
			left_room.emit(message.get("reason", ""))
		"match_started", "match_resumed":
			_sync_deadline = 0
			_clear_action()
			_resume_pending = false
			_attempts = 0
			in_match = true
			if type == "match_started":
				match_started.emit(message)
			else:
				match_resumed.emit(message)
		"game_event":
			if message.name == "game_over":
				_sync_deadline = 0
				_resume_pending = false
				in_match = false
			game_event.emit(message.name, message.data, int(message.get("seq", 0)))
		"error":
			if not message.has("id"):
				server_error.emit(message.get("code", ""), message.get("message", ""))
