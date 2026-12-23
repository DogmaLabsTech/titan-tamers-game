extends GameTest
## Every place's own file (assets/story/places/<id>/place.gd, the world kit: docs/world-kit.md) holds
## only keys the kit knows, and its models, sounds, tunes and path material exist (PlaceKit.problems),
## so a typo fails here instead of quietly leaving something out (inside each part too). Planted mistakes
## are caught.


func run() -> void:
	for id: String in PlaceMaps.PLACES:
		var problems: PackedStringArray = PlaceKit.problems(PlaceMaps.of(id))
		check(problems.is_empty(), "%s's data has no mistakes (%s)" % [id, ", ".join(problems)])
	var planted: Dictionary = PlaceMaps.PLACES["shellport"].duplicate()
	planted.merge({"landmark": [], "music": {"wild": "zorblax"}, "ground": {"path": "lava"},
			"trees": [{"at": Vector2.ZERO, "kind": "res://assets/story/places/zorblax.glb"}]}, true)
	var found: PackedStringArray = PlaceKit.problems(planted)
	check(found.size() == 4, "a planted typo, tune, material and model are each caught (%s)" % ", ".join(found))
	var uncut: Dictionary = PlaceMaps.PLACES["shellport"].duplicate()
	uncut["cuts"] = [-16.0, "zorblax"]
	check(PlaceKit.problems(uncut).size() == 1, "a cut that is no number is caught (%s)" % ", ".join(PlaceKit.problems(uncut)))
	uncut["cuts"] = [-16.0]
	uncut["no_shadow"] = ["res://assets/story/places/zorblax.glb"]
	check(PlaceKit.problems(uncut).size() == 1, "a shadowless model that stands nowhere is caught (%s)" % ", ".join(PlaceKit.problems(uncut)))
	# A landmark never reads "no_shadow" (its own shadow copy casts), so naming one is a mistake.
	var whole: Dictionary = PlaceMaps.of("shellport").duplicate()
	whole["no_shadow"] = [str(whole["landmarks"][0]["model"])]
	check(PlaceKit.problems(whole).size() == 1, "a landmark among the shadowless models is caught (%s)" % ", ".join(PlaceKit.problems(whole)))
	var inner: Dictionary = PlaceMaps.PLACES["shellport"].duplicate()
	inner.merge({"ground": {"path": "brick", "colors": [], "marks": [{"at": Vector2.ZERO, "texture": "res://assets/story/places/none.png"}]},
			"light": {"fog_dens": 0.4}, "landmarks": [{"model": "res://assets/story/house-red.glb"}],
			"terrain": {"rivers": [{"width": 2.0}]}, "ambient": [{"sound": "wind", "reach": 0.0, "volume": 3.0}],
			"props": [{"modle": "bench", "at": Vector2.ZERO}]}, true)
	var deep: PackedStringArray = PlaceKit.problems(inner)
	var wanted: Array[String] = ["ground: unknown key 'colors'", "light: unknown key 'fog_dens'", "landmarks: needs 'at'",
		"rivers: needs 'points'", "no texture at 'res://assets/story/places/none.png'", "ambient: reach 0.0 is under 0.5 m",
		"ambient: volume 3.0 is not 0 to 1", "props: unknown key 'modle'", "props: needs 'model'"]
	check(deep.size() == wanted.size() and wanted.all(func(w: String) -> bool: return deep.has(w)), "a misspelt inner key, a missing needed key and a missing texture are each caught (%s)" % ", ".join(deep))
