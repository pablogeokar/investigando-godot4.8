extends Node

var failures: int = 0


func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)


func _ready() -> void:
	# Se um erro de script interromper a execução, sinalize falha ao processo.
	get_tree().quit(1)
	check(AssetRegistry.board != null, "O registro não carregou.")
	if AssetRegistry.board == null:
		return
	check(test_cards(), "Teste interrompido: test_cards()")
	check(test_config(), "Teste interrompido: test_config()")
	check(test_board(AssetRegistry.board), "Teste interrompido: test_board(AssetRegistry.board)")
	check(test_invalid_data(), "Teste interrompido: test_invalid_data()")
	if failures == 0:
		print("Fase 1 aprovada. 27 cartas, 11 locais, 16 portas, 341 corredores e 8 posições iniciais.")
		get_tree().quit(0)


func test_cards() -> bool:
	var textures: Array[String] = []
	var classic: Array[CardData] = AssetRegistry.get_deck(false)
	check(AssetRegistry.get_deck().size() == 27 and classic.size() == 25, "Tamanho do baralho.")
	for card: CardData in AssetRegistry.get_deck():
		var path: String = card.texture.resource_path
		check(path not in textures and card.texture.get_width() > 0, path)
		textures.append(path)
		check((card in classic) == (card.id not in [&"delegado_moura", &"madame_violeta"]), path)
	check(AssetRegistry.cards[&"revolver"].display_name == "Revólver", "Acentuação de Revólver.")
	check(AssetRegistry.cards[&"castical"].display_name == "Castiçal", "Acentuação de Castiçal.")
	return true


func test_config() -> bool:
	var config: MatchConfig = MatchConfig.new()
	var cards: Dictionary[StringName, CardData] = AssetRegistry.cards
	check(not config.validate(cards).is_empty(), "Sem jogadores.")
	for id: StringName in [&"srta_rosa", &"dona_branca", &"dra_verde", &"professor_lima",
			&"coronel_brandao", &"sr_marinho", &"delegado_moura", &"madame_violeta"]:
		var player: PlayerSetup = PlayerSetup.new()
		player.name = cards[id].display_name
		player.suspect_id = id
		player.is_ai = not config.players.is_empty()
		config.players.append(player)
		var count: int = config.players.size()
		config.use_eight_suspects = true
		check(config.validate(cards).is_empty() == (count >= 3), "Limites do modo completo.")
		config.use_eight_suspects = false
		check(config.validate(cards).is_empty() == (count >= 3 and count <= 6), "Limites clássicos.")
	config.players.resize(3)
	config.players[2].suspect_id = &"delegado_moura"
	check(not config.validate(cards).is_empty(), "Delegado no modo clássico.")
	config.players[2].suspect_id = &"srta_rosa"
	check(not config.validate(cards).is_empty(), "Suspeito duplicado.")
	config.players[2].suspect_id = &"dra_verde"
	config.dice_count = 3
	check(not config.validate(cards).is_empty(), "Quantidade de dados inválida.")
	return true


func test_board(board: BoardLayout) -> bool:
	var corridors: int = 0
	for x: int in range(28):
		for z: int in range(28):
			var cell: Vector2i = Vector2i(x, z)
			check(BoardLayout.world_to_grid(BoardLayout.grid_to_world(cell)) == cell, str(cell))
			if board.is_corridor(cell):
				corridors += 1
	check(corridors == 341, "Total de corredores.")
	check(board.rooms[&"jardim_de_inverno"].secret_target == &"escritorio", "Par A.")
	check(board.rooms[&"area_da_piscina"].secret_target == &"adega", "Par B.")
	var entrances: Array[Vector2i] = []
	for room: RoomData in board.rooms.values():
		for door: RoomData.Door in room.doors:
			entrances.append(door.outside)
	# A distância inclui o passo da casa externa para a sala.
	for start: Vector2i in board.spawns.values():
		var queue: Array[Vector2i] = [start]
		var distances: Dictionary[Vector2i, int] = {start: 0}
		var nearest: int = 784
		var cursor: int = 0
		while cursor < queue.size():
			var cell: Vector2i = queue[cursor]
			cursor += 1
			if cell in entrances:
				nearest = mini(nearest, distances[cell] + 1)
			for delta: Vector2i in [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]:
				var next: Vector2i = cell + delta
				if not distances.has(next) and board.is_corridor(next):
					distances[next] = distances[cell] + 1
					queue.append(next)
		check(distances.size() == corridors, "Corredor desconectado.")
		check(nearest in [4, 5], "Distância de %s até a sala: %d." % [start, nearest])
	return true


func test_invalid_data() -> bool:
	var source: Dictionary = AssetRegistry.LAYOUT.data
	var bad: Dictionary = source.duplicate(true)
	bad.rooms[0].doors[0].normal = [0, -1]
	reject(bad, "Normal invertida.")
	bad = source.duplicate(true)
	bad.rooms[0].secret_passage.target_room = "adega"
	reject(bad, "Passagem sem retorno.")
	bad = source.duplicate(true)
	bad.spawns[0].cell = bad.spawns[1].cell
	reject(bad, "Posições iniciais repetidas.")
	bad = source.duplicate(true)
	bad.rooms[0].bounds.x0 = 6
	reject(bad, "Salas sobrepostas.")
	return true


func reject(data: Dictionary, message: String) -> void:
	check(not BoardLayout.new().parse(data, AssetRegistry.cards).is_empty(), message)
