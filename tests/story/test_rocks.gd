extends GameTest
## The rock of the places behind the star gates and of Shellport's cliffs wears its place's own painted stone
## (scripts/story/rock_import.gd, shell_import.gd), in one draw a mesh; what is no stone (gold, wood, sails) lies on
## the picture's plain corner. The isles of the two heaviest places stay inside their triangle budget.

const PAINT: String = "res://assets/story/paint/stone/%s.png"
const PLACES: Dictionary[String, String] = {"ember-deep": "basalt", "thunder-shelf": "slate", "moonwater-cove": "tide", "star-garden": "night", "lantern-hollow": "old"}
## The rock of each place, and the most triangles the isles of the two heaviest may have.
const ROCKS: Dictionary[String, Array] = {
	"ember-deep": ["cavern", "columns", "deep-wall", "push-crystal", "crystal-seat"],
	"thunder-shelf": ["isle-0", "isle-5", "wind-stone", "wind-ring", "pillars", "wind-tree"],
	"moonwater-cove": ["cavern", "cove-wall", "tide-rock"],
	"star-garden": ["isle-0", "isle-5", "crescent", "moon-tree"],
	"lantern-hollow": ["old-stone", "step-stone", "star-stone", "lantern-tree", "night-tree", "thicket", "bush"]}
const ISLES: Dictionary[String, int] = {"thunder-shelf": 13100, "star-garden": 5690}


func run() -> void:
	for id: String in ROCKS:
		for model: String in ROCKS[id]:
			_wears("res://assets/story/places/%s/%s.glb" % [id, model], PAINT % PLACES[id])
	_wears("res://assets/story/places/shellport/landmarks/gorge-cliffs.glb", PAINT % "gorge")
	for id: String in ISLES:
		var total: int = 0
		for k: int in 6:
			for mesh: Mesh in _meshes("res://assets/story/places/%s/isle-%d.glb" % [id, k]):
				for i: int in mesh.get_surface_count():
					total += (mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		check(total > 0 and total <= ISLES[id], "%s's six isles stay inside their budget (%d of %d triangles)" % [id, total, ISLES[id]])


## The model's Palette surfaces wear `paint`, and there is only one a mesh.
func _wears(path: String, paint: String) -> void:
	var worn: int = 0
	var most: int = 0
	for mesh: Mesh in _meshes(path):
		var here: int = 0
		for i: int in mesh.get_surface_count():
			var material := mesh.surface_get_material(i) as BaseMaterial3D
			if material == null or material.albedo_texture == null or material.albedo_texture.resource_path != paint:
				continue
			here += 1
			check(material.vertex_color_use_as_albedo, "%s keeps its own colours under the picture" % path.get_file())
		worn += here
		most = maxi(most, here)
	check(worn > 0 and most == 1, "%s wears %s, in one draw a mesh (%d)" % [path.get_file(), paint.get_file(), worn])


func _meshes(path: String) -> Array[Mesh]:
	var out: Array[Mesh] = []
	var scene: Node = (load(path) as PackedScene).instantiate()
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		out.append((found as MeshInstance3D).mesh)
	scene.free()
	return out
