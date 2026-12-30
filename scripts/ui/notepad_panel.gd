class_name NotepadPanel
extends PanelContainer

const U = preload("res://scripts/ui/case_ui.gd")
const SIGNS := ["·", "✗", "✓", "?"]
const COLORS := [Color("#8a7154"), Color("#8e2026"), Color("#166346"), Color("#234978")]
var _notes: DeductionNotepad
var _summary: Label
var _rows: Dictionary = {}
var _highlight := false
var highlight_open: CheckButton
var _body_margin_top := 34


func draw_notes(player: PlayerState, players: Array[PlayerState], close: Callable) -> void:
	_notes = player.notepad
	var vp := U.viewport_size(self)
	var margins := U.safe_margins(self)
	var compact := U.is_compact(self)
	var style := StyleBoxFlat.new()
	style.bg_color = Color("#f3e6ca")
	style.border_color = Color("#4a301d")
	var border_sz := 5 if compact else 8
	style.border_width_left = border_sz
	style.border_width_right = border_sz
	style.border_width_bottom = border_sz
	style.border_width_top = 10 if compact else 14
	style.set_corner_radius_all(10)
	style.shadow_color = Color(0, 0, 0, 0.56)
	style.shadow_size = 14
	style.shadow_offset = Vector2(0, 5)
	style.content_margin_left = 10 if compact else 18
	style.content_margin_right = 10 if compact else 18
	style.content_margin_top = 28 if compact else _body_margin_top
	style.content_margin_bottom = 8 if compact else 10
	var paper := ShaderMaterial.new()
	paper.shader = preload("res://assets/shaders/notepad_paper.gdshader")
	material = paper
	add_theme_stylebox_override("panel", style)

	var body := U.box(self, false, 3)
	# Vintage serif heading with magnifying glass icon and antique close button.
	var heading := U.box(body, true, 8)
	heading.alignment = BoxContainer.ALIGNMENT_CENTER
	var title_wrap := U.box(heading, true, 6)
	title_wrap.size_flags_horizontal = SIZE_EXPAND_FILL
	title_wrap.alignment = BoxContainer.ALIGNMENT_CENTER
	var heading_lbl := U.label(title_wrap, "Bloco de " + player.name, 17 if compact else 21, U.INK, true)
	# Com reticências o tamanho mínimo é zero; o rótulo precisa expandir para aparecer.
	heading_lbl.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	heading_lbl.size_flags_horizontal = SIZE_EXPAND_FILL
	U.picture(title_wrap, U.sprite("icon_magnifier"), Vector2(20, 20) if compact else Vector2(24, 24))
	var close_btn := U.button(heading, "Fechar", close, U.WALNUT)
	close_btn.add_theme_font_size_override("font_size", 13)
	U.divider(body, false, 180.0 if compact else 220.0, 12.0 if compact else 14.0)

	_summary = U.label(body, "", 12 if compact else 14, U.SEPIA, false)
	_summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var toggle := U.toggle(body, "Destacar cartas em aberto", false)
	highlight_open = toggle
	toggle.add_theme_font_override("font", U.serif_font(false))
	toggle.add_theme_font_size_override("font_size", 13 if compact else 14)
	toggle.add_theme_color_override("font_color", U.CREAM)
	toggle.add_theme_color_override("font_hover_color", U.BRASS_LIGHT)
	toggle.add_theme_color_override("font_pressed_color", U.BRASS_LIGHT)
	toggle.add_theme_color_override("font_hover_pressed_color", U.BRASS_LIGHT)
	toggle.toggled.connect(func(value: bool) -> void:
		_highlight = value
		_refresh())

	# Visual order starts with the owner ("Eu"), while marks remain indexed by seat.
	var columns: Array[PlayerState] = [player]
	for seat: PlayerState in players:
		if seat.index != _notes.viewer:
			columns.append(seat)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = SIZE_EXPAND_FILL
	scroll.follow_focus = true
	body.add_child(scroll)
	var grid := GridContainer.new()
	grid.columns = columns.size() + 1
	grid.add_theme_constant_override("h_separation", 6 if compact else 4)
	grid.add_theme_constant_override("v_separation", 4 if compact else 0)
	scroll.add_child(grid)
	grid.size_flags_horizontal = SIZE_EXPAND_FILL
	U.label(grid, "Carta", 14 if compact else 15, U.INK, true).custom_minimum_size.x = 119 if compact else 186
	var own := U.label(grid, "Eu", 14 if compact else 15, U.INK, true)
	own.custom_minimum_size.x = 42 if compact else 46
	own.mouse_filter = MOUSE_FILTER_STOP
	own.tooltip_text = AssetRegistry.cards[player.suspect_id].display_name
	var headers: Array[Control] = [own]
	for seat: PlayerState in columns:
		if seat.index != _notes.viewer:
			headers.append(_character_header(grid, seat, columns.size() > 5 or compact, compact))

	var empty := StyleBoxEmpty.new()
	var titles: Array[Label] = []
	grid.draw.connect(func() -> void:
		for header: Control in headers:
			var x := header.position.x - 2
			grid.draw_line(Vector2(x, 2), Vector2(x, grid.size.y), Color("#7a5a3838"), 1.0)
		for title: Label in titles:
			var y := title.position.y + title.size.y - 1
			grid.draw_line(Vector2(0, y), Vector2(grid.size.x, y), Color("#8f72504a"), 1.0))
	grid.sort_children.connect(grid.queue_redraw)

	for category: int in range(3):
		var cat_lbl := U.label(grid, ["SUSPEITOS", "ARMAS", "LOCAIS"][category], 12 if compact else 13, Color("#6b1e1a"), true)
		cat_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		for j: int in range(columns.size()):
			U.label(grid, "—", 12, Color("#9e7a54"))
		for id: StringName in _notes.groups[category]:
			var title := U.label(grid, AssetRegistry.cards[id].display_name, 13, U.INK, false)
			titles.append(title)
			title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
			var buttons: Array[Button] = []
			buttons.resize(players.size())
			for seat: PlayerState in columns:
				var cell := Button.new()
				cell.flat = true
				cell.mouse_default_cursor_shape = CURSOR_POINTING_HAND
				cell.focus_mode = FOCUS_NONE
				cell.custom_minimum_size = Vector2(44, 44) if compact else Vector2(34, 0)
				cell.tooltip_text = "%s • %s" % [_identity(seat), title.text]
				cell.add_theme_font_size_override("font_size", 16 if compact else 13)
				for key: String in ["normal", "pressed", "hover"]:
					cell.add_theme_stylebox_override(key, empty)
				cell.pressed.connect(_mark.bind(id, seat.index))
				grid.add_child(cell)
				buttons[seat.index] = cell
			_rows[id] = [title, category, buttons]
	var legend := U.label(body, "✗ Não tem     ✓ Tem     ? Talvez     · Sem marca", 12 if compact else 13, U.SEPIA)
	legend.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	legend.add_theme_font_override("font", U.serif_font(false))
	_refresh()
	# Reserve a altura real do cabeçalho e da legenda, inclusive quando quebram linha.
	var fit_grid := func() -> void:
		if not is_instance_valid(grid) or not grid.is_inside_tree():
			return
		var chrome := body.get_combined_minimum_size().y - scroll.get_combined_minimum_size().y
		var available := vp - Vector2(margins.x + margins.z, margins.y + margins.w) - style.get_minimum_size()
		var content := grid.get_combined_minimum_size()
		scroll.custom_minimum_size = Vector2(minf(maxf(content.x, 356.0), available.x - 4.0),
				minf(content.y + 12.0, maxf(84.0, available.y - chrome - 4.0)))
	body.minimum_size_changed.connect(fit_grid, CONNECT_DEFERRED)
	grid.minimum_size_changed.connect(fit_grid, CONNECT_DEFERRED)
	if is_inside_tree():
		fit_grid.call_deferred()
	else:
		tree_entered.connect(fit_grid, CONNECT_ONE_SHOT | CONNECT_DEFERRED)


func _identity(seat: PlayerState) -> String:
	var character := AssetRegistry.cards[seat.suspect_id].display_name
	if seat.is_ai or seat.name == character:
		return character
	return "%s (%s)" % [character, seat.name]


func _character_header(grid: GridContainer, seat: PlayerState, compact: bool, mobile := false) -> VBoxContainer:
	var header := U.box(grid, false, 0) as VBoxContainer
	header.custom_minimum_size.x = (72 if grid.columns <= 4 else 94) if mobile else (136 if compact else 152)
	header.size_flags_horizontal = SIZE_EXPAND_FILL
	header.mouse_filter = MOUSE_FILTER_STOP
	header.tooltip_text = _identity(seat)
	var character := AssetRegistry.cards[seat.suspect_id].display_name
	var title := U.label(header, character, 11 if mobile else (13 if compact else 14), U.INK, true)
	title.mouse_filter = MOUSE_FILTER_IGNORE
	if mobile:
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if not seat.is_ai:
		var human := U.label(header, seat.name, 11 if mobile else 12, Color("#734227"))
		human.mouse_filter = MOUSE_FILTER_IGNORE
		human.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		human.max_lines_visible = 2
		human.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	return header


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
			cell.add_theme_color_override("font_hover_color", Color("#b8621a"))
	_summary.text = "Em aberto    %d suspeitos   •   %d armas   •   %d locais" % left


func _draw() -> void:
	var w := size.x
	var h := size.y
	# Brass corner protector plates and rivets on the dark leather backing board.
	for c: Array in [
		[Vector2(4, h - 4), Vector2(4, h - 22), Vector2(22, h - 4), Vector2(9, h - 9)],
		[Vector2(w - 4, h - 4), Vector2(w - 4, h - 22), Vector2(w - 22, h - 4), Vector2(w - 9, h - 9)],
	]:
		draw_colored_polygon(PackedVector2Array([c[0], c[1], c[2]]), Color("#9c783b"))
		draw_circle(c[3], 2.2, Color("#f0d386"), true, -1, true)
		draw_circle(c[3] + Vector2(0, 0.8), 2.2, Color("#4a3316"), false, 0.8, true)

	# Delicate parchment corner flourishes framing the header.
	var tl := U.sprite("corner_tl")
	var tr := U.sprite("corner_tr")
	var f_tint := Color(0.66, 0.49, 0.27, 0.42)
	draw_texture_rect(tl, Rect2(Vector2(14, 34), Vector2(26, 26)), false, f_tint)
	draw_texture_rect(tr, Rect2(Vector2(w - 40, 34), Vector2(26, 26)), false, f_tint)

	# Subtle dashed tear perforation line under the spiral rings.
	var perf_y := 32.0
	var x := 14.0
	while x < w - 18.0:
		draw_line(Vector2(x, perf_y), Vector2(minf(x + 5.0, w - 18.0), perf_y), Color("#8c704c68"), 1.2)
		x += 10.0

	# Top double-ring antique brass spiral binding.
	var step := 32.0
	var sx := 28.0
	while sx < w - 24.0:
		var hole := Vector2(sx, 21.0)
		draw_circle(hole + Vector2(0, 1.0), 4.6, Color("#fff2d3"), true, -1, true)
		draw_circle(hole, 4.1, Color("#2f1c11"), true, -1, true)
		# Double brass wire loops wrapping over the top edge.
		for dx: float in [-2.8, 2.8]:
			var bx := sx + dx
			var p0 := Vector2(bx, 22.0)
			var p1 := Vector2(bx + 1.5, -10.0)
			draw_line(p0 + Vector2(1.2, 1.0), p1 + Vector2(1.2, 1.0), Color("#3b2414"), 3.2, true)
			draw_line(p0, p1, Color("#b68740"), 2.6, true)
			draw_line(p0 + Vector2(-0.6, 0), p1 + Vector2(-0.6, 0), Color("#f6db96"), 1.0, true)
		sx += step
