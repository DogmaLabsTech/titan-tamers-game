extends SceneTree
## Writes Galecrest's place.gd (the world kit's keys, docs/world-kit.md) from GaleLayout.place(), with
## each building's door width measured from its own model's Door mesh, and blender/sets.json (where
## each set's pieces stand, for build_sets.py). Run from the repo root after changing the layout or a
## building (and then build_sets.py, when a set's pieces moved):
##   godot --headless --path . --audio-driver Dummy --script res://assets/story/places/galecrest/make_place.gd
## tests/story/test_galecrest_place.gd fails when place.gd or sets.json and the layout disagree.

const OUT: String = "res://assets/story/places/galecrest/place.gd"
const SETS_OUT: String = "res://assets/story/places/galecrest/blender/sets.json"
const HEAD: String = """extends RefCounted
## Galecrest's own keys (place id "galecrest"): merged over its entry in PlaceMaps.PLACES
## (scripts/game/place_maps.gd), a key here replacing the same key there. Every key the world kit
## knows, its default and an example: docs/world-kit.md.
##
## MADE BY make_place.gd FROM gale_layout.gd: change the layout there and run make_place.gd again
## (never edit this file by hand; tests/story/test_galecrest_place.gd checks the two agree).

const PLACE: Dictionary = """


func _init() -> void:
	var made: String = text()
	if made.is_empty():
		quit(1)
		return
	var file := FileAccess.open(OUT, FileAccess.WRITE)
	if file == null:
		push_error("make_place: cannot write %s (%s)" % [OUT, error_string(FileAccess.get_open_error())])
		quit(1)
		return
	file.store_string(made)
	file.close()
	print("make_place: wrote %s" % OUT)
	var sets := FileAccess.open(SETS_OUT, FileAccess.WRITE)
	if sets == null:
		push_error("make_place: cannot write %s (%s)" % [SETS_OUT, error_string(FileAccess.get_open_error())])
		quit(1)
		return
	sets.store_string(GaleLayout.sets_json())
	sets.close()
	print("make_place: wrote %s" % SETS_OUT)
	quit()


## place.gd's whole text for the current layout and models.
static func text() -> String:
	var widths: Dictionary = door_widths()
	if widths.size() < GaleLayout.OUTSIDES.size():
		return ""
	return HEAD + var_to_str(GaleLayout.place(PlaceMaps.PLACES["galecrest"], widths)) + "\n"


## Each building's door width (m): the x size of its own model's Door mesh, as placed in the model
## (its own and its parents' scale). A building whose model has
## no Door mesh is left out, with an error naming it (and then place.gd is not written).
static func door_widths() -> Dictionary:
	var out: Dictionary = {}
	for building: String in GaleLayout.OUTSIDES:
		var root: Node3D = (load(GaleLayout.OUTSIDES[building]) as PackedScene).instantiate() as Node3D
		var door: MeshInstance3D = root.find_child("Door", true, false) as MeshInstance3D
		if door == null or door.mesh == null:
			push_error("make_place: the %s's model %s has no Door mesh" % [building, GaleLayout.OUTSIDES[building]])
		else:
			var placed: Transform3D = Transform3D.IDENTITY
			var at: Node = door
			while at != root and at is Node3D:
				placed = (at as Node3D).transform * placed
				at = at.get_parent()
			out[building] = snappedf((placed * door.mesh.get_aabb()).size.x, 0.01)
		root.free()
	return out
