class_name CaseIcons
extends Control

## Crisp anti-aliased vintage brass glyphs matching the UI concept sheet.
enum Kind { EYE, PAUSE, GAVEL, CARDS, SCALES, CHECK, CROSS, MAGNIFIER, ARROW_LEFT, ARROW_RIGHT }

var kind: Kind = Kind.EYE
var tint := Color("#e8c67d")
var stroke := 2.0


static func make(icon_kind: Kind, icon_size := 22.0, color := Color("#e8c67d")) -> CaseIcons:
	var node := CaseIcons.new()
	node.kind = icon_kind
	node.tint = color
	node.custom_minimum_size = Vector2.ONE * icon_size
	node.size = Vector2.ONE * icon_size
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return node


static var _cache: Dictionary = {}


static func texture(icon_kind: Kind, px := 32, color := Color("#e8c67d")) -> ImageTexture:
	var key := "%d_%d_%s" % [int(icon_kind), px, color.to_html()]
	if _cache.has(key):
		return _cache[key]
	var img := Image.create(px, px, false, Image.FORMAT_RGBA8)
	var s := float(px)
	for y: int in range(px):
		for x: int in range(px):
			var p := Vector2(x + 0.5, y + 0.5) / s
			var a := _sample(icon_kind, p)
			if a > 0.0:
				img.set_pixel(x, y, Color(color.r, color.g, color.b, color.a * a))
	var tex := ImageTexture.create_from_image(img)
	_cache[key] = tex
	return tex


static func _seg(p: Vector2, a: Vector2, b: Vector2) -> float:
	var pa := p - a
	var ba := b - a
	var h := clampf(pa.dot(ba) / maxf(ba.dot(ba), 0.00001), 0.0, 1.0)
	return (pa - ba * h).length()


static func _box(p: Vector2, center: Vector2, half: Vector2) -> float:
	var d := (p - center).abs() - half
	return Vector2(maxf(d.x, 0.0), maxf(d.y, 0.0)).length() + minf(maxf(d.x, d.y), 0.0)


static func _rbox(p: Vector2, center: Vector2, half: Vector2, r: float) -> float:
	return _box(p, center, half - Vector2(r, r)) - r


static func _aa(d: float, w := 0.025) -> float:
	return clampf(1.0 - smoothstep(-w, w, d), 0.0, 1.0)


static func _sample(k: Kind, p: Vector2) -> float:
	match k:
		Kind.EYE:
			var q := p - Vector2(0.5, 0.5)
			var upper := (q - Vector2(0, 0.31)).length() - 0.53
			var lower := (q + Vector2(0, 0.31)).length() - 0.53
			var lens := maxf(upper, lower)
			var rim := absf(lens) - 0.048
			var iris := absf(q.length() - 0.145) - 0.036
			var pupil := q.length() - 0.075
			return maxf(_aa(rim, 0.022), maxf(_aa(iris, 0.020), _aa(pupil, 0.020)))
		Kind.PAUSE:
			var l := _rbox(p, Vector2(0.35, 0.5), Vector2(0.095, 0.31), 0.03)
			var r := _rbox(p, Vector2(0.65, 0.5), Vector2(0.095, 0.31), 0.03)
			return _aa(minf(l, r), 0.02)
		Kind.GAVEL:
			# Tilted hammer head + handle + base block.
			var c := Vector2(0.45, 0.39)
			var ang := -0.78
			var r := (p - c).rotated(-ang)
			var head := _rbox(r, Vector2.ZERO, Vector2(0.115, 0.20), 0.025)
			var cap1 := _rbox(r, Vector2(0, -0.20), Vector2(0.135, 0.035), 0.015)
			var cap2 := _rbox(r, Vector2(0, 0.20), Vector2(0.135, 0.035), 0.015)
			var handle := _seg(p, Vector2(0.48, 0.43), Vector2(0.84, 0.77)) - 0.042
			var base := _rbox(p, Vector2(0.30, 0.80), Vector2(0.20, 0.055), 0.02)
			var base_top := _rbox(p, Vector2(0.30, 0.72), Vector2(0.14, 0.038), 0.015)
			var d := minf(minf(head, minf(cap1, cap2)), minf(handle, minf(base, base_top)))
			return _aa(d, 0.02)
		Kind.CARDS:
			# Three fanned cards.
			var a := 0.0
			for spec: Array in [[Vector2(0.34, 0.54), -0.34], [Vector2(0.49, 0.50), -0.11], [Vector2(0.63, 0.51), 0.14]]:
				var rp := (p - (spec[0] as Vector2)).rotated(-float(spec[1]))
				var outer := absf(_rbox(rp, Vector2.ZERO, Vector2(0.155, 0.245), 0.028)) - 0.024
				var fill_d := _rbox(rp, Vector2.ZERO, Vector2(0.14, 0.23), 0.022)
				if spec[0] == Vector2(0.63, 0.51):
					# Front card shows diamond inner frame.
					var inner := absf(_rbox(rp, Vector2.ZERO, Vector2(0.10, 0.175), 0.012)) - 0.015
					var diamond := (absf(rp.x) + absf(rp.y)) - 0.068
					a = maxf(a, maxf(_aa(outer, 0.018), maxf(_aa(inner, 0.016), _aa(diamond, 0.018))))
				else:
					a = maxf(a, _aa(outer, 0.018) * 0.92)
					if fill_d < -0.02 and a < 0.05:
						a = 0.0
			return a
		Kind.CHECK:
			var s1 := _seg(p, Vector2(0.18, 0.52), Vector2(0.41, 0.75)) - 0.075
			var s2 := _seg(p, Vector2(0.41, 0.75), Vector2(0.84, 0.27)) - 0.075
			return _aa(minf(s1, s2), 0.02)
		Kind.CROSS:
			var s1 := _seg(p, Vector2(0.24, 0.24), Vector2(0.76, 0.76)) - 0.068
			var s2 := _seg(p, Vector2(0.76, 0.24), Vector2(0.24, 0.76)) - 0.068
			return _aa(minf(s1, s2), 0.02)
		Kind.SCALES:
			var pillar := _seg(p, Vector2(0.5, 0.16), Vector2(0.5, 0.80)) - 0.032
			var foot := _rbox(p, Vector2(0.5, 0.83), Vector2(0.18, 0.036), 0.015)
			var beam := _seg(p, Vector2(0.17, 0.26), Vector2(0.83, 0.26)) - 0.026
			var finial := (p - Vector2(0.5, 0.15)).length() - 0.05
			var l1 := _seg(p, Vector2(0.20, 0.26), Vector2(0.10, 0.56)) - 0.014
			var l2 := _seg(p, Vector2(0.20, 0.26), Vector2(0.30, 0.56)) - 0.014
			var pan_l := maxf(absf((p - Vector2(0.20, 0.52)).length() - 0.12), 0.56 - p.y) - 0.024
			var r1 := _seg(p, Vector2(0.80, 0.26), Vector2(0.70, 0.56)) - 0.014
			var r2 := _seg(p, Vector2(0.80, 0.26), Vector2(0.90, 0.56)) - 0.014
			var pan_r := maxf(absf((p - Vector2(0.80, 0.52)).length() - 0.12), 0.56 - p.y) - 0.024
			var d := minf(minf(pillar, foot), minf(beam, finial))
			d = minf(d, minf(minf(l1, l2), pan_l))
			d = minf(d, minf(minf(r1, r2), pan_r))
			return _aa(d, 0.018)
		Kind.MAGNIFIER:
			var ring := absf((p - Vector2(0.42, 0.42)).length() - 0.24) - 0.048
			var h := _seg(p, Vector2(0.60, 0.60), Vector2(0.84, 0.84)) - 0.055
			return _aa(minf(ring, h), 0.02)
		Kind.ARROW_LEFT:
			var s1 := _seg(p, Vector2(0.64, 0.20), Vector2(0.32, 0.50)) - 0.068
			var s2 := _seg(p, Vector2(0.32, 0.50), Vector2(0.64, 0.80)) - 0.068
			return _aa(minf(s1, s2), 0.02)
		Kind.ARROW_RIGHT:
			var s1 := _seg(p, Vector2(0.36, 0.20), Vector2(0.68, 0.50)) - 0.068
			var s2 := _seg(p, Vector2(0.68, 0.50), Vector2(0.36, 0.80)) - 0.068
			return _aa(minf(s1, s2), 0.02)
	return 0.0


func _draw() -> void:
	var tex := texture(kind, maxi(24, int(maxf(size.x, size.y) * 2.0)), tint)
	draw_texture_rect(tex, Rect2(Vector2.ZERO, size), false)
