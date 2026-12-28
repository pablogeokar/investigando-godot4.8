class_name NotepadPanel
extends PanelContainer

const U = preload("res://scripts/ui/case_ui.gd")
const SIGNS := ["·", "✗", "✓", "?"]
const COLORS := [Color("#856e54"), U.RED, Color("#126546"), U.BLUE]
var _notes: DeductionNotepad
var _summary: Label
var _rows: Dictionary = {}
var _highlight := false


func draw_notes(player: PlayerState, players: Array[PlayerState], close: Callable) -> void:
	_notes = player.notepad
	var style: StyleBoxFlat = U.THEME.get_stylebox("panel", "PanelContainer").duplicate()
	style.bg_color = Color("#f4e6c8")
	style.set_content_margin_all(12)
	style.content_margin_left = 34
	var paper := ShaderMaterial.new()
	paper.shader = preload("res://assets/shaders/notepad_paper.gdshader")
	material = paper
	add_theme_stylebox_override("panel", style)
	var body := U.box(self, false, 4)
	var heading := U.box(body, true)
	U.label(heading, "Bloco de " + player.name, 23, U.INK, true).size_flags_horizontal = SIZE_EXPAND_FILL
	U.button(heading, "Fechar", close)
	_summary = U.label(body, "", 16, U.INK)
	var toggle := U.toggle(body, "Destacar cartas em aberto", false)
	toggle.add_theme_color_override("font_color", U.CREAM)
	toggle.add_theme_color_override("font_hover_color", U.GOLD)
	toggle.toggled.connect(func(value: bool) -> void:
		_highlight = value
		_refresh())
	# A ordem visual começa pelo dono. As marcas continuam indexadas pelo assento.
	var columns: Array[PlayerState] = [player]
	for seat: PlayerState in players:
		if seat.index != _notes.viewer:
			columns.append(seat)
	var grid := GridContainer.new()
	grid.columns = columns.size() + 1
	grid.add_theme_constant_override("h_separation", 3)
	grid.add_theme_constant_override("v_separation", 0)
	body.add_child(grid)
	U.label(grid, "Carta", 16, U.INK, true).custom_minimum_size.x = 190
	for seat: PlayerState in columns:
		var nameplate := "Eu" if seat.index == _notes.viewer else "J%d" % (seat.index + 1)
		var header := U.label(grid, nameplate, 15, U.INK, true)
		header.size_flags_horizontal = SIZE_EXPAND_FILL
		header.mouse_filter = MOUSE_FILTER_STOP
		header.tooltip_text = seat.name
	var empty := StyleBoxEmpty.new()
	var titles: Array[Label] = []
	grid.draw.connect(func() -> void:
		for title: Label in titles:
			var y := title.position.y + title.size.y - 1
			grid.draw_line(Vector2(0, y), Vector2(grid.size.x, y), Color("#436b8b55")))
	grid.sort_children.connect(grid.queue_redraw)
	for category: int in range(3):
		U.label(grid, ["SUSPEITOS", "ARMAS", "LOCAIS"][category], 15, U.RED, true)
		for j: int in range(columns.size()):
			U.label(grid, "—", 14, U.RED)
		for id: StringName in _notes.groups[category]:
			var title := U.label(grid, AssetRegistry.cards[id].display_name, 15, U.INK)
			titles.append(title)
			title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
			var buttons: Array[Button] = []
			buttons.resize(players.size())
			for seat: PlayerState in columns:
				var cell := Button.new()
				cell.flat = true
				cell.mouse_default_cursor_shape = CURSOR_POINTING_HAND
				cell.focus_mode = FOCUS_NONE
				cell.custom_minimum_size.x = 35
				cell.tooltip_text = "%s • %s" % [seat.name, title.text]
				cell.add_theme_font_size_override("font_size", 15)
				for key: String in ["normal", "pressed", "hover"]:
					cell.add_theme_stylebox_override(key, empty)
				cell.pressed.connect(_mark.bind(id, seat.index))
				grid.add_child(cell)
				buttons[seat.index] = cell
			_rows[id] = [title, category, buttons]
	U.label(body, "✗ Não tem     ✓ Tem     ? Talvez     · Sem marca", 15, U.INK)
	_refresh()


func _mark(id: StringName, index: int) -> void:
	_notes.cycle_mark(id, index)
	AudioManager.play("pencil")
	_refresh()


func _refresh() -> void:
	var left := [0, 0, 0]
	for id: StringName in _rows:
		var row: Array = _rows[id]
		var marks: Array = _notes.marks[id]
		var open := DeductionNotepad.Mark.YES not in marks
		if open:
			left[row[1]] += 1
		row[0].add_theme_color_override("font_color", U.RED if open and _highlight else U.INK)
		for i: int in range(marks.size()):
			var cell: Button = row[2][i]
			cell.text = SIGNS[marks[i]]
			if marks[i] == DeductionNotepad.Mark.NO and _notes.automatic and i != _notes.viewer and _notes.eliminated_from_player[i].has(id):
				cell.text = "–"
			cell.add_theme_color_override("font_color", U.INK if i == _notes.viewer else COLORS[marks[i]])
			cell.add_theme_color_override("font_hover_color", Color("#b76018"))
	_summary.text = "Em aberto    %d suspeitos   •   %d armas   •   %d locais" % left


func _draw() -> void:
	# Margem pautada, perfurações e espiral de latão.
	draw_line(Vector2(26, 2), Vector2(26, size.y - 2), Color("#ac414572"), 1.2)
	for y: int in range(22, int(size.y) - 10, 30):
		var hole := Vector2(12, y)
		draw_circle(hole + Vector2.DOWN, 4.8, Color("#fff3d1"), true, -1, true)
		draw_circle(hole, 4.4, Color("#382316"), true, -1, true)
		var edge := Vector2(-4, y + 3)
		draw_line(edge + Vector2.DOWN, hole + Vector2.DOWN, Color("#452d1d"), 4, true)
		draw_line(edge, hole, Color("#bd8745"), 3, true)
		draw_line(edge - Vector2.DOWN, hole - Vector2.DOWN, Color("#ffe4a2"), 1, true)
