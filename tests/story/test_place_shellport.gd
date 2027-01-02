extends PlacesKit
## Shellport's own build (assets/story/places/shellport/). Phase 1, from the
## files alone: every own model loads within its triangle budget, every landmark casts its shadow
## from its coarse copy only (shell_import.gd), the ground pictures are small, and there are 40 and
## more props. Then in the built place: nothing floats or sinks, no two different ground marks lie on
## each other (they would flicker), nothing blocks a building's door or the paths and trail, every
## person and trainer stands clear, a trainer spots the tamer, and Travel works from the signpost.
## Phase 2: old saves with the tamer standing in Shellport (its start, door steps, paths, the old
## trail to the falls, the grass) still come back to that spot. Made-up saves only, never the player's.
## (The shared walk and visit, tests/story/test_place_*_shellport.gd, walk it end to end and use its doors.)

const ID: String = "shellport"
const DIR: String = "res://assets/story/places/shellport/"
## Triangle budgets per own model, by folder (a landmark's: its drawn meshes, not its shadow copy).
## (Plants: a tree of branching limbs with a leaf cluster on every twig, not a few big lumps; about
## 30 stand in the place, a dozen in a view. Buildings: built from the shared painted parts
## (scripts/story/blender/house_kit.py), 10,900 to 13,900 each, the furnished room inside included; the shared
## limit for such houses is 14,000, and Godot thins them with distance.)
const BUDGETS: Dictionary[String, int] = {"buildings": 14000, "landmarks": 9000, "props": 700, "plants": 1300}
## A shadow copy keeps at most this share of its landmark's triangles.
const CASTER_SHARE: float = 0.35
## How far a building model may reach past its footprint (eaves, porch steps; m), how near its
## Door's hinge must be to the doorway's west side (m), and how deep in the door's wall it may sit
## (a thick log or stone wall sets the door back; m).
const EAVES: float = 1.1
const DOOR_NEAR: float = 0.2
const DOOR_RECESS: float = 0.4
## The ground pictures' largest side (pixels).
const MARK_SIDE: int = 512
## Own props needed (in named scenes), not counting plants, the blocking marker or the forest.
const PROPS_NEEDED: int = 40
## The wild area (north of the town's wall) holds at least this many own props and plants, and these
## scenes; the place has at least this many own tree kinds; its fight stage this many own models.
const WILD_PROPS_NEEDED: int = 95
const WILD_FROM: float = -16.0
const GORGE_SCENES: Array[String] = ["gorge-scenes.glb", "gorge-mist.glb", "gorge-dressing.glb", "trestle.glb", "trestle-deck.glb", "blockhouse.glb",
	"old-mill-ruins.glb", "swimming-hole.glb", "spring-brook.glb"]
const TREE_KINDS_NEEDED: int = 7
## The covered bridge's mouth lanterns (the bridge at (0, 23), the lanterns 1.95 m either side of each
## mouth, 0.26 m out from it).
const BRIDGE_LAMPS: Array[Vector2] = [Vector2(-1.95, 15.74), Vector2(1.95, 15.74), Vector2(-1.95, 30.26), Vector2(1.95, 30.26)]
## The models of the light on the water (Beam), each with its mesh of paper lanterns and how many float there
## ([light's model, the lanterns' model, their mesh, how many]).
const NIGHT_LIGHT: Array[Array] = [["gorge-mist.glb", "spring-brook.glb", "SpringBrook", 7], ["river-night.glb", "river-night.glb", "DoeLanterns", 12]]
## Landmarks of light and mist alone, which cast no shadow.
const LIGHT_ONLY: Array[String] = ["gorge-mist.glb"]
## Landmarks of many leaf-card plants no one walks among, which cast no shadow either.
const THICKETS: Array[String] = ["bank-plants.glb", "valley-forest.glb"]
## A floating lantern's paper is lower than this (m; the strings over the street hang higher), and it stands
## this near its light on the water.
const AFLOAT: float = 1.0
const LANTERN_NEAR: float = 0.6
## Shade on the paths stays green-brown: at noon the ambient light's blue is at most this much of its green
## (a blue tint of 1.49 turns the cobbles navy).
const SHADE_BLUE_MOST: float = 1.1
const FIGHT_OWN_NEEDED: int = 8
## A model's lowest point may sit this far under the ground (rooted) but never above it (floating).
const SUNK_MOST: float = 1.0
const FLOAT_MOST: float = 0.05
## Landmarks that sit on another (the covered bridge's roof on its lower walls): how high their foot may be.
## (The mist lies over the water on purpose; the far forest's lowest boughs hang just over the ground.)
const LIFTED_MARKS: Dictionary[String, float] = {"covered-bridge-roof.glb": 2.6, "gorge-mist.glb": 0.3, "river-night.glb": 0.1,
	"valley-forest.glb": 0.1, "trestle-deck.glb": 5.3}
## Over how many of its last metres the spring brook breaks up (build_landmarks.py).
const MELT: float = 0.7
## What hangs over the trail, and where the tamer stands hidden behind it ([model, spot]).
const OVER_THE_TRAIL: Array[Array] = [["trail-arch.glb", Vector2(0.0, -17.0)], ["rope-bridge.glb", Vector2(-2.6, -52.0)]]
## The way over the stepping stones, from bank to bank, between the gorge river's two halves.
const SHOALS: Array[Vector2] = [Vector2(-12.4, -37.5), Vector2(-3.4, -37.3)]
## How high the bushes of a bank's stretch may stand (the banks' tops; the other thickets stand on the ground).
const BANK_TOP: float = 1.2
## The blocking marker (an empty model for a post drawn in a scene model) is under the ground on purpose.
const MARKER: String = "block.glb"
## The box a walker needs (m: across, high, deep), its middle this high.
const WALKER: Vector3 = Vector3(0.6, 1.0, 0.6)
const WALKER_UP: float = 0.8
## How far apart the path samples are (m).
const SAMPLE: float = 0.5
## The paths in the town (Main Street and the two cross paths, ends just inside the walls) and the
## trail with its spur to the falls' overlook, from the place's middle.
const TOWN_PATHS: Array = [[Vector2(0.0, 14.0), Vector2(0.0, -15.0)], [Vector2(-12.6, -1.0), Vector2(12.6, -1.0)],
	[Vector2(-12.6, 10.0), Vector2(12.6, 10.0)]]
const TRAIL: Array[Vector2] = [Vector2(0.0, -16.0), Vector2(0.5, -24.0), Vector2(2.5, -31.0), Vector2(1.5, -38.0),
	Vector2(1.5, -46.0), Vector2(-2.0, -51.5), Vector2(-3.5, -53.5)]
## The ground marks that may lie over each other (the same picture, the same look either way).
const SAME_LOOK: String = "gravel.png"
## Where an old save may have left the tamer: the town's start and paths, the old trail's corners
## (it ran on to the falls) and its grass and homes, from the place's middle.
const OLD_SPOTS: Array[Vector2] = [Vector2(0.0, 12.5), Vector2(0.0, 10.0), Vector2(-11.5, 10.0), Vector2(11.5, 10.0),
	Vector2(0.0, -1.0), Vector2(-12.5, -1.0), Vector2(12.5, -1.0), Vector2(0.0, -16.0), Vector2(0.5, -24.0),
	Vector2(2.5, -31.0), Vector2(1.5, -38.0), Vector2(1.5, -46.0), Vector2(-2.0, -51.5), Vector2(-3.5, -53.5),
	Vector2(8.0, -51.0), Vector2(-3.5, -24.0)]
## A save in chapter 2 (the Sprout Badge won, Shellport reached), so its people and trainers stand there.
const STORY_FLAGS: Array[String] = ["ch2_arrived"]
const OLD_SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first"], "coins": 77}'


func run() -> void:
	# Checks how a landmark goes see-through, which only the high camera makes it do.
	FollowCamera.opens_with = FollowCamera.HIGH
	var watch: ErrorWatch = ErrorWatch.start()
	await visit_shellport()
	no_error_lines(watch)


func visit_shellport() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/shellport-save.json" % checkout
	if phase() == 1:
		models_within_budget()
		buildings_match()
		the_gorge_is_full()
		shade_is_not_navy()
		night_light_is_soft()
		the_brook_runs()
		the_falls_run()
		painted_all_over()
		await the_built_place()
		next_phase()
	else:
		await old_saves_come_back()
	clear()


## Every own model loads within its folder's budget; landmarks cast their shadow from a coarse copy only.
func models_within_budget() -> void:
	var count: int = 0
	for folder: String in BUDGETS:
		for name: String in DirAccess.get_files_at(DIR + folder):
			if not name.ends_with(".glb"):
				continue
			var path: String = DIR + folder + "/" + name
			var packed: PackedScene = load(path) as PackedScene
			check(packed != null, "%s loads" % path)
			if packed == null:
				continue
			count += 1
			var scene: Node = packed.instantiate()
			var drawn: int = 0
			var cast: int = 0
			var casters: int = 0
			var shadowed: int = 0
			for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
				var mesh_node := found as MeshInstance3D
				if mesh_node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
					casters += 1
					cast += triangles(mesh_node.mesh)
				else:
					drawn += triangles(mesh_node.mesh)
					if mesh_node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
						shadowed += 1
			scene.free()
			check(drawn > 0 and drawn <= BUDGETS[folder], "%s has %d triangles (at most %d)" % [path, drawn, BUDGETS[folder]])
			if folder == "landmarks":
				check(casters == (0 if name in LIGHT_ONLY or name in THICKETS else 1) and shadowed == 0 and cast <= drawn * CASTER_SHARE,
						"%s casts its shadow from one coarse copy (%d copies, %d triangles; %d meshes still cast)" % [path, casters, cast, shadowed])
	check(count >= 50, "Shellport has its own models (%d)" % count)
	for name: String in DirAccess.get_files_at(DIR + "marks"):
		if name.ends_with(".png"):
			var picture: Texture2D = load(DIR + "marks/" + name) as Texture2D
			check(picture != null and maxi(picture.get_width(), picture.get_height()) <= MARK_SIDE,
					"the ground picture %s is small (%s)" % [name, picture.get_size() if picture != null else Vector2.ZERO])
	var props: int = 0
	for entry: Variant in PlaceMaps.of(ID)["props"]:
		var model: String = str(PlaceKit.prop_spec(entry)["model"])
		if model.contains("/props/") and not model.ends_with(MARKER):
			props += 1
	check(props >= PROPS_NEEDED, "Shellport has %d own props (%d needed)" % [props, PROPS_NEEDED])


## The Tide Flats is full: 40 and more own props and plants north of
## the town, its named scenes, several own tree kinds; the town plays its own tune; the fight stage
## stands Shellport's own models round the field; the mist is see-through and casts no shadow, with
## fireflies and a moonbeam for the night.
func the_gorge_is_full() -> void:
	var data: Dictionary = PlaceMaps.of(ID)
	var wild: int = 0
	for entry: Variant in data["props"]:
		var spec: Dictionary = PlaceKit.prop_spec(entry)
		var model: String = str(spec["model"])
		if model.begins_with(DIR) and not model.ends_with(MARKER) and (spec["at"] as Vector2).y < WILD_FROM:
			wild += 1
	check(wild >= WILD_PROPS_NEEDED, "the gorge has %d own props and plants (%d needed)" % [wild, WILD_PROPS_NEEDED])
	var marks: Array[String] = []
	for mark: Dictionary in data["landmarks"]:
		marks.append(str(mark["model"]).get_file())
	for scene: String in GORGE_SCENES:
		check(marks.has(scene), "the gorge has its %s" % scene)
	var kinds: Dictionary = {}
	for tree: Variant in data["trees"]:
		if tree is Dictionary and str((tree as Dictionary).get("kind", "")).begins_with(DIR):
			kinds[str(tree["kind"])] = true
	check(kinds.size() >= TREE_KINDS_NEEDED, "Shellport has %d own tree kinds (%d needed)" % [kinds.size(), TREE_KINDS_NEEDED])
	# Its own tunes (the shared per-place table, unless a key of its own names other pieces).
	for kind: String in ["town", "wild", "room"]:
		var piece: String = StoryMusic.piece_for(ID, kind)
		check(piece.begins_with("river"), "Shellport's %s plays its own river tune (%s)" % [kind, piece])
	var own: int = 0
	for item: Array in (FightPlaces.LOOKS[ID] as Dictionary)["wild_props"]:
		if str(item[0]).begins_with(DIR):
			own += 1
			check(ResourceLoader.exists(str(item[0])), "the fight stage's %s exists" % item[0])
	check(own >= FIGHT_OWN_NEEDED, "the fight stage stands %d of Shellport's own models (%d needed)" % [own, FIGHT_OWN_NEEDED])
	var mist: Node = (load(DIR + "landmarks/gorge-mist.glb") as PackedScene).instantiate()
	var named: Dictionary = {}
	for found: Node in mist.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := found as MeshInstance3D
		for i: int in mesh_node.mesh.get_surface_count():
			var look: BaseMaterial3D = mesh_node.mesh.surface_get_material(i) as BaseMaterial3D
			named[look.resource_name if look != null else ""] = true
			if look == null or look.resource_name != "Glass":
				continue
			check(look.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED,
					"the mist %s is see-through (so it casts no shadow)" % mesh_node.name)
			var alphas: PackedColorArray = mesh_node.mesh.surface_get_arrays(i)[Mesh.ARRAY_COLOR]
			var lowest: float = 1.0
			for colour: Color in alphas:
				lowest = minf(lowest, colour.a)
			check(lowest < 0.05, "the mist %s fades out at its edges (lowest alpha %.2f)" % [mesh_node.name, lowest])
	# The night's own lights in it: fireflies glowing their own colour and the moonbeam on the falls.
	for wanted: String in ["Glass", "Beam"]:
		check(named.has(wanted), "the gorge's mist model has its %s surface (%s)" % [wanted, named.keys()])
	mist.free()


## The shade on the ground (the noon ambient light with Shellport's own over it) is no bluer than green.
func shade_is_not_navy() -> void:
	var light: Dictionary = PlaceMaps.of(ID)["light"]
	var noon: Color = DayCycle.moody(DayCycle.values_at(0.5), 0.5, {}, light)["ambient"]
	check(noon.b <= noon.g * SHADE_BLUE_MOST, "the noon shade is not navy (ambient %s)" % noon)
	var night: Color = DayCycle.moody(DayCycle.values_at(0.0), 0.0, {}, light)["ambient"]
	check(night.b > night.r * 1.5, "the night is still blue (ambient %s)" % night)
	var dusk: Color = DayCycle.moody(DayCycle.values_at(0.72), 0.72, {}, light)["ambient"]
	check(dusk.r <= dusk.g * 1.05, "the dusk shade is not orange (ambient %s)" % dusk)


## The night's light on the water fades out at its edges and takes no haze (or it would be a pale slab
## from far off), and every floating lantern stands in its own light.
func night_light_is_soft() -> void:
	for pair: Array in NIGHT_LIGHT:
		var name: String = pair[0]
		var scene: Node3D = (load(DIR + "landmarks/" + name) as PackedScene).instantiate() as Node3D
		var lit: Array[Vector3] = []
		var beams: int = 0
		for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
			var mesh_node := found as MeshInstance3D
			if mesh_node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				continue
			for i: int in mesh_node.mesh.get_surface_count():
				var look: BaseMaterial3D = mesh_node.mesh.surface_get_material(i) as BaseMaterial3D
				if look == null or not DayCycle.is_beam(look):
					continue
				beams += 1
				check(look.disable_fog, "%s's night light takes no haze" % name)
				DayCycle.make_beam(look)
				check(look.albedo_color.srgb_to_linear().g <= 1.0, "%s's night light is painted in its own colours, no gain on top (%.2f)" % [name, look.albedo_color.srgb_to_linear().g])
				var seen: float = DayCycle.beam_strength(1.0, PlaceMaps.of("shellport")["light"])
				check(seen > 0.25 and seen < 0.7, "%s's night light shows on the water and is no slab (%.2f)" % [name, seen])
				var arrays: Array = mesh_node.mesh.surface_get_arrays(i)
				var spots: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
				var clear: int = 0
				for k: int in colours.size():
					if colours[k].a < 0.05:
						clear += 1
					elif colours[k].r > colours[k].b * 2.0:
						lit.append(spots[k])
				check(clear > colours.size() / 10, "%s's night light fades out at its edges (%d of %d clear)" % [name, clear, colours.size()])
		check(beams == 1, "%s has its night light (%d)" % [name, beams])
		var holder: Node = (load(DIR + "landmarks/" + str(pair[1])) as PackedScene).instantiate()
		# A long landmark's meshes are its stretches, numbered ("DoeLanterns1", "DoeLanterns2").
		var afloat: Array[Vector2] = []
		for found: Node in holder.find_children(str(pair[2]) + "*", "MeshInstance3D", true, false):
			if String(found.name).rstrip("0123456789") == str(pair[2]):
				afloat.append_array(lantern_spots(found as MeshInstance3D))
		holder.free()
		check(afloat.size() == int(pair[3]), "%s has %d paper lanterns on the water (%d needed)" % [pair[1], afloat.size(), pair[3]])
		for at: Vector2 in afloat:
			check(lit.any(func(v: Vector3) -> bool: return Vector2(v.x, v.z).distance_to(at) < LANTERN_NEAR), "%s: the lantern at %s lights the water" % [name, at])
		scene.free()


## Where the floating lanterns of `lanterns` stand: the middles of its low "Glow" corners, gathered by nearness.
static func lantern_spots(lanterns: MeshInstance3D) -> Array[Vector2]:
	var groups: Array[Array] = []
	if lanterns != null:
		for i: int in lanterns.mesh.get_surface_count():
			if lanterns.mesh.surface_get_material(i).resource_name != "Glow":
				continue
			for v: Vector3 in lanterns.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
				if v.y > AFLOAT:
					continue
				var flat := Vector2(v.x, v.z)
				var near: Array = groups.filter(func(g: Array) -> bool: return flat.distance_to(g[0]) < 1.0)
				if near.is_empty():
					groups.append([flat])
				else:
					(near[0] as Array).append(flat)
	var out: Array[Vector2] = []
	for group: Array in groups:
		var sum := Vector2.ZERO
		for flat: Vector2 in group:
			sum += flat
		out.append(sum / group.size())
	return out


## The spring brook's water is drawn with its own shader and carries its flow in the vertex colours.
func the_brook_runs() -> void:
	var scene: Node = (load(DIR + "landmarks/spring-brook.glb") as PackedScene).instantiate()
	var water: MeshInstance3D = scene.find_child("BrookWater", true, false) as MeshInstance3D
	check(water != null, "the brook has its water")
	if water != null:
		var look: ShaderMaterial = water.mesh.surface_get_material(0) as ShaderMaterial
		check(look != null and look.shader != null and look.shader.resource_path == DIR + "brook.gdshader", "the brook's water has its shader")
		var along: float = 0.0
		var widest: float = 0.0
		var across: bool = true
		var ends: Array[Vector2] = []  # how far along, how near the end (blue)
		for colour: Color in water.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR] as PackedColorArray:
			along = maxf(along, colour.a * 32.0)
			across = across and (absf(colour.r - 0.5) < 0.01 or colour.r < 0.01 or colour.r > 0.99)
			widest = maxf(widest, colour.g * 4.0)
			ends.append(Vector2(colour.a * 32.0, colour.b))
		check(along > 15.0 and along < 31.0, "its colours say how far along each point is (%.1f m)" % along)
		check(across, "its colours say how far across each point is: a bank or the middle")
		check(widest > 1.5 and widest < 3.2, "its colours say how wide it runs (%.2f m at most)" % widest)
		# At its mouth it breaks up into the river; without that its end is a straight cut across the water.
		check(ends.all(func(at: Vector2) -> bool: return at.y > 0.95 if at.x > along - 0.05 else (at.y < 0.05 if at.x < along - MELT else true)),
				"it melts into the river over its last %.1f m, and nowhere else" % MELT)
	scene.free()


## The falls' water is drawn with its own shader and carries what that reads in its vertex colours.
func the_falls_run() -> void:
	var scene: Node = (load(DIR + "landmarks/gorge-cliffs.glb") as PackedScene).instantiate()
	var water: MeshInstance3D = scene.find_child("FallsWater", true, false) as MeshInstance3D
	check(water != null, "the falls have their water")
	if water != null:
		var look: ShaderMaterial = water.mesh.surface_get_material(0) as ShaderMaterial
		check(look != null and look.shader != null and look.shader.resource_path == DIR + "falls.gdshader", "the falls' water has its shader")
		check(look != null and look.get_shader_parameter(&"streaks") is Texture2D, "the falls wear their painted streaks")
		var down: float = 0.0
		var foam: int = 0
		for colour: Color in water.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR] as PackedColorArray:
			if colour.b > 0.5:
				foam += 1
			else:
				down = maxf(down, colour.a * 16.0)
		check(down > 8.0 and down < 15.9, "its colours say how far down each point is (%.1f m)" % down)
		check(foam > 20, "its foam spreads over the pool (%d corners)" % foam)
	scene.free()


## Every own model wears its painted picture: buildings, landmarks and props the trim sheet on their
## plain colours, trees and plants the plants' sheet in the leaf shader (which DayCycle shades).
func painted_all_over() -> void:
	for folder: String in BUDGETS:
		for name: String in DirAccess.get_files_at(DIR + folder):
			if not name.ends_with(".glb") or name == MARKER:
				continue
			var scene: Node = (load(DIR + folder + "/" + name) as PackedScene).instantiate()
			var painted: int = 0
			for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
				var mesh_node := found as MeshInstance3D
				if mesh_node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
					continue
				for i: int in mesh_node.mesh.get_surface_count():
					var look: Material = mesh_node.mesh.surface_get_material(i)
					if folder == "plants" or name in THICKETS:
						var leafy: ShaderMaterial = look as ShaderMaterial
						painted += 1
						check(leafy != null and leafy.shader != null and leafy.shader.resource_path in DayCycle.SHADE_SHADERS \
								and leafy.get_shader_parameter(&"leaves") is Texture2D, "%s wears the plants' picture in the leaf shader" % name)
					elif look.resource_name == "Palette":
						painted += 1
						check((look as BaseMaterial3D).albedo_texture != null, "%s wears the painted trim sheet" % name)
			check(painted > 0 or name in LIGHT_ONLY, "%s has painted parts" % name)
			scene.free()


## Each own building model fits the footprint place.gd gives the kit, stands on the ground, and has
## its Door hinged at the doorway's west side on the door's wall (the building contract, docs/world-kit.md).
func buildings_match() -> void:
	var buildings: Dictionary = PlaceMaps.of(ID)["buildings"]
	for kind: String in buildings:
		var entry: Dictionary = buildings[kind]
		if not entry.has("model"):
			continue  # The daycare: the game's own building, with its own contract (BuildingList).
		var packed: PackedScene = load(str(entry["model"])) as PackedScene
		if packed == null:
			check(false, "the %s's model loads" % kind)
			continue
		var scene: Node3D = packed.instantiate() as Node3D
		var box := AABB()
		var first: bool = true
		for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
			var mesh_node := found as MeshInstance3D
			var part: AABB = (mesh_node.global_transform if mesh_node.is_inside_tree() else local_to(scene, mesh_node)) * mesh_node.mesh.get_aabb()
			box = part if first else box.merge(part)
			first = false
		var size: Array = entry["footprint"]
		check(box.size.x <= float(size[0]) + 2.0 * EAVES and box.size.z <= float(size[2]) + 2.0 * EAVES and box.size.y <= float(size[1]) + 0.3,
				"the %s fits its footprint %s (model %s)" % [kind, size, box.size])
		check(absf(box.position.y) < 0.1, "the %s stands on the ground (foot %.2f)" % [kind, box.position.y])
		var door: Node3D = scene.find_child("Door", true, false) as Node3D
		var hinge := Vector2(float(entry["door"][0]) - float(entry["door_width"]) / 2.0, float(entry["door"][1]))
		var at: Vector3 = local_to(scene, door).origin if door != null else Vector3.INF
		check(door != null and absf(at.x - hinge.x) < DOOR_NEAR and at.z <= hinge.y + 0.05 and at.z >= hinge.y - DOOR_RECESS,
				"the %s's door is hinged at %s, at most %.1f m in its wall (model %s)" % [kind, hinge, DOOR_RECESS, at])
		scene.free()


## The transform of `node` from `root` (neither in the tree).
static func local_to(root: Node3D, node: Node3D) -> Transform3D:
	var out: Transform3D = Transform3D()
	var at: Node = node
	while at != null and at != root:
		out = (at as Node3D).transform * out
		at = at.get_parent()
	return out


static func triangles(mesh: Mesh) -> int:
	var total: int = 0
	if mesh == null:
		return 0
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		total += (index.size() if not index.is_empty() else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
	return total


func the_built_place() -> void:
	var data: Dictionary = JSON.parse_string(SAVE)
	data["badges"] = ["first"]
	data["flags"] = ChapterKit.DONE_FLAGS[1] + STORY_FLAGS
	write(JSON.stringify(data))
	StoryLife.in_scripts = true
	await router.go("story")
	await settle()
	await steps(4)
	travel().go_now(ID)
	await steps(4)
	check(travel().area == ID and travel().place != null, "Shellport is built")
	if travel().place == null:
		return
	nothing_floats()
	await the_bridge_roof_fades()
	marks_do_not_flicker()
	lights_glow_at_night()
	await ways_are_clear()
	await signpost_travels()
	await a_trainer_spots()
	# Last: a talk of the story starts on the way to the falls, and holds the tamer.
	await the_ways_over_the_trail_fade()
	StoryLife.in_scripts = false


## The lowest point of every landmark, own prop and own tree touches the ground (or roots under it).
func nothing_floats() -> void:
	var place: PlaceArea = travel().place
	var ground: float = place.global_position.y
	var checked: int = 0
	var marks: Array = PlaceMaps.of(ID)["landmarks"]
	if place.landmarks != null:
		for holder: Node in place.landmarks.get_children():
			var index: int = String(holder.name).trim_prefix("Landmark").to_int()
			var lift: float = LIFTED_MARKS.get(str(marks[index]["model"]).get_file(), 0.0) if index < marks.size() else 0.0
			var low: float = INF
			for found: Node in holder.find_children("*", "MeshInstance3D", true, false):
				var mesh_node := found as MeshInstance3D
				if mesh_node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
					var foot: float = lowest(mesh_node.mesh, mesh_node.global_transform)
					low = minf(low, foot)
					if marks[index]["model"].get_file() in THICKETS:
						var high: float = BANK_TOP if String(mesh_node.name).begins_with("Banks") else 0.1
						check(foot - ground <= high + FLOAT_MOST, "the thicket %s stands on its ground (foot %.2f)" % [mesh_node.name, foot - ground])
			checked += 1
			check(low - ground <= lift + FLOAT_MOST and low - ground >= -SUNK_MOST, "the landmark %s stands on the ground (foot %.2f)" % [holder.name, low - ground])
	for rows: ModelRows in [place.own_props, place.own_trees]:
		if rows == null:
			continue
		for found: Node in rows.get_children():
			var row := found as MultiMeshInstance3D
			if row == null:
				continue
			var path: String = rows_path(rows, row)
			if path.ends_with(MARKER):
				continue
			var multi: MultiMesh = row.multimesh
			for i: int in multi.instance_count:
				var low: float = lowest(multi.mesh, row.global_transform * multi.get_instance_transform(i)) - ground
				checked += 1
				check(low <= FLOAT_MOST and low >= -SUNK_MOST, "%s copy %d stands on the ground (foot %.2f)" % [path.get_file(), i, low])
	check(checked > 100, "every model was checked (%d)" % checked)


## The model a row of `rows` draws: ModelRows names each row after its model's file, then a number.
static func rows_path(rows: ModelRows, row: MultiMeshInstance3D) -> String:
	var base: String = String(row.name).rstrip("0123456789")
	for copy: Array in rows.copies:
		if str(copy[0]).get_file().get_basename().to_pascal_case().replace("-", "") == base:
			return str(copy[0])
	return ""


static func lowest(mesh: Mesh, where: Transform3D) -> float:
	var low: float = INF
	if mesh == null:
		return low
	for s: int in mesh.get_surface_count():
		for v: Vector3 in mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
			low = minf(low, (where * v).y)
	return low


## The lantern glass, the windows and the kettle's fire (the "Glow" material of the place's own
## models) shine at night and only softly by day.
func lights_glow_at_night() -> void:
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	var glows: Array[BaseMaterial3D] = DayCycle.glow_materials(travel().place)
	check(glows.size() >= 5, "Shellport's own models have lights (%d glowing materials)" % glows.size())
	var held: bool = day.held
	var time: float = day.time
	day.held = true
	day.time = 0.0
	day.apply()
	var dark: Array[String] = []
	for material: BaseMaterial3D in glows:
		# A painted house's leaves are the other way round: the sun shines through them by day, at night they are dark.
		if material.resource_name == "Leaves":
			check(material.emission_energy_multiplier < 0.05, "no light in the leaves at night (%.2f)" % material.emission_energy_multiplier)
		elif material.emission_energy_multiplier < 1.0:
			dark.append("%s %.2f" % [material.resource_path, material.emission_energy_multiplier])
	check(dark.is_empty(), "they shine at night (%s)" % ", ".join(dark))
	# The covered bridge's four mouth lanterns each light a pool on the ground (each is its own glow surface).
	var lamp_pools: LampPools = day.lamp_pools()
	var pools: Array[Array] = []
	if lamp_pools != null:
		pools = lamp_pools.pools
	for lamp: Vector2 in BRIDGE_LAMPS:
		var spot: Vector3 = PlaceMaps.world(ID, lamp)
		var lit: bool = pools.any(func(pool: Array) -> bool:
			var at: Vector3 = pool[0]
			return Vector2(at.x - spot.x, at.z - spot.z).length() < 0.5)
		check(lit, "the bridge lantern at %s lights a pool at night (%d pools)" % [lamp, pools.size()])
	day.time = 0.5
	day.apply()
	check(glows.all(func(m: BaseMaterial3D) -> bool: return m.emission_energy_multiplier < 1.0), "and softly at noon")
	day.time = time
	day.held = held
	day.apply()


## At the town's start the covered bridge's roof (between the camera and the tamer) fades, so the
## tamer shows; the bridge below it stays solid; north in the town the roof comes back.
func the_bridge_roof_fades() -> void:
	var fader: SeeThrough = screen().see_through()
	var marks: Array = PlaceMaps.of(ID)["landmarks"]
	var roof: Node = null
	var low: Node = null
	for i: int in marks.size():
		match str(marks[i]["model"]).get_file():
			"covered-bridge-roof.glb":
				roof = travel().place.landmarks.get_child(i)
			"covered-bridge.glb":
				low = travel().place.landmarks.get_child(i)
	check(roof != null and low != null, "the covered bridge and its roof stand in Shellport")
	if roof == null or low == null:
		return
	tamer().place_at(PlaceMaps.start(ID))
	screen().camera().snap()
	await steps(30)
	check(fader.fade_of(roof) > 0.3, "the bridge's roof fades with the tamer at the start (%.2f)" % fader.fade_of(roof))
	# The deck and lower walls have no box of their own, so nothing fades them with the roof.
	var watched: Array[Node] = []
	for mark: Array in travel().place.landmark_boxes():
		watched.append(mark[1])
	check(watched.has(roof) and not watched.has(low), "only the roof, not the deck and lower walls, can fade")
	tamer().place_at(PlaceMaps.world(ID, Vector2(0.0, 0.0)))
	screen().camera().snap()
	await steps(30)
	check(fader.fade_of(roof) < 0.05, "the roof comes back with the tamer up the street (%.2f)" % fader.fade_of(roof))


## The trail arch and the rope bridge fade while they hide the tamer who walks under them, and come back after.
func the_ways_over_the_trail_fade() -> void:
	var fader: SeeThrough = screen().see_through()
	var marks: Array = PlaceMaps.of(ID)["landmarks"]
	for over: Array in OVER_THE_TRAIL:
		var node: Node = null
		for i: int in marks.size():
			if str(marks[i]["model"]).get_file() == over[0]:
				node = travel().place.landmarks.get_child(i)
		check(node != null, "%s stands in Shellport" % over[0])
		if node == null:
			continue
		tamer().place_at(PlaceMaps.world(ID, over[1]))
		screen().camera().snap()
		await steps(30)
		check(fader.fade_of(node) > 0.3, "%s fades with the tamer behind it (%.2f)" % [over[0], fader.fade_of(node)])
		tamer().place_at(PlaceMaps.world(ID, Vector2(0.0, 0.0)))
		screen().camera().snap()
		await steps(30)
		check(fader.fade_of(node) < 0.05, "%s comes back with the tamer up the street (%.2f)" % [over[0], fader.fade_of(node)])


## No two ground marks with different pictures lie on each other (at one height they would flicker).
func marks_do_not_flicker() -> void:
	var marks: Array = (PlaceMaps.of(ID)["ground"] as Dictionary)["marks"]
	for a: int in marks.size():
		for b: int in range(a + 1, marks.size()):
			var one: Dictionary = marks[a]
			var two: Dictionary = marks[b]
			if str(one.get("texture", "")).get_file() == SAME_LOOK and str(two.get("texture", "")).get_file() == SAME_LOOK:
				continue
			var overlap: Array = Geometry2D.intersect_polygons(outline(one), outline(two))
			check(overlap.is_empty(), "the ground marks %d (%s) and %d (%s) do not lie on each other" % [a, str(one.get("texture", "")).get_file(), b, str(two.get("texture", "")).get_file()])


static func outline(mark: Dictionary) -> PackedVector2Array:
	var half: Vector2 = (mark.get("size", Vector2.ONE) as Vector2) / 2.0
	# Godot's rotation.y turns x toward -z: in the (x, z) plane that is a turn by -angle.
	var turn: float = -deg_to_rad(float(mark.get("turn", 0.0)))
	var middle: Vector2 = mark["at"]
	var out := PackedVector2Array()
	for corner: Vector2 in [Vector2(-half.x, -half.y), Vector2(half.x, -half.y), Vector2(half.x, half.y), Vector2(-half.x, half.y)]:
		out.append(middle + corner.rotated(turn))
	return out


## A walker's box fits in front of every door, along the town's paths and the trail, and where every
## person and trainer of Shellport stands.
func ways_are_clear() -> void:
	await steps(2)
	var houses: HouseLife = travel().place.houses
	for i: int in houses.get_child_count():
		var house: Node3D = houses.get_child(i) as Node3D
		var size: Vector3 = houses.shapes[i]["size"]
		var data: Dictionary = (PlaceMaps.of(ID)["buildings"] as Dictionary)[houses.buildings[i]]
		var along: float = float(data["door"][0]) if data.has("door") else house.to_local(houses.door_of(i)[0]).x
		for step: float in [0.6, 1.2, 1.8]:
			var hit: String = blocker(house.to_global(Vector3(along, 0.0, size.z / 2.0 + step)), [])  # Turned as the house is.
			check(hit.is_empty(), "nothing blocks the %s's door %.1f m out (%s)" % [houses.buildings[i], step, hit])
	# The story's people may stand on a path (they are the story's, not the place's): the walk goes round them.
	var life: StoryLife = screen().get_node_or_null("StoryLife") as StoryLife
	check(life != null, "the story is running")
	if life == null:
		return
	var people: Array[RID] = []
	for id: String in life.figures:
		people.append((life.figures[id] as StoryFigure).get_rid())
	var ways: Array = TOWN_PATHS.duplicate()
	for k: int in TRAIL.size() - 1:
		ways.append([TRAIL[k], TRAIL[k + 1]])
	ways.append(SHOALS)
	for way: Array in ways:
		var a: Vector2 = way[0]
		var b: Vector2 = way[1]
		var count: int = ceili(a.distance_to(b) / SAMPLE)
		var blocked: Array[String] = []
		for k: int in count + 1:
			var at: Vector2 = a.lerp(b, float(k) / count)
			var hit: String = blocker(PlaceMaps.world(ID, at), people)
			if not hit.is_empty():
				blocked.append("%s at %s" % [hit, at])
		check(blocked.is_empty(), "nothing blocks the way %s to %s (%s)" % [a, b, ", ".join(blocked)])
	var standing: int = 0
	for id: String in life.figures:
		var figure: StoryFigure = life.figures[id]
		if not figure.visible or not PlaceMaps.contains(ID, figure.global_position):
			continue
		standing += 1
		var hit: String = blocker(figure.global_position, people)
		check(hit.is_empty(), "%s stands clear of Shellport's things (%s)" % [id, hit])
	check(standing >= 6, "Shellport's people and trainers stand there (%d)" % standing)


## The first body (not the tamer or `skip`) a walker's box at `feet` would hit: its name and parent, or "".
func blocker(feet: Vector3, skip: Array[RID]) -> String:
	var space: PhysicsDirectSpaceState3D = tamer().get_world_3d().direct_space_state
	var box := BoxShape3D.new()
	box.size = WALKER
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = box
	query.collision_mask = tamer().collision_mask
	query.exclude = skip + [tamer().get_rid()]
	query.transform = Transform3D(Basis(), Vector3(feet.x, travel().place.global_position.y + WALKER_UP, feet.z))
	var hits: Array[Dictionary] = space.intersect_shape(query, 1)
	if hits.is_empty():
		return ""
	var body: Node = hits[0]["collider"] as Node
	return "%s/%s" % [body.get_parent().name, body.name] if body != null else "something"


## Travel opens by Shellport's signpost and takes the tamer to Hearthfield; then back.
func signpost_travels() -> void:
	tamer().place_at(travel().sign_spot() + Vector3(1.2, 0.0, 0.4))
	screen().camera().snap()
	await steps(3)
	check(travel().prompt.visible, "Travel shows by Shellport's signpost")
	await press_key(KEY_ENTER)
	await steps(2)
	check(travel().panel.visible, "the travel panel opens there")
	var choice: Button = travel().choices.get_node_or_null(GamePlaces.HEARTHFIELD.to_pascal_case()) as Button
	check(choice != null, "it offers Hearthfield")
	if choice == null:
		return
	await tap(choice)
	await until(func() -> bool: return not travel().travelling() and not travel().panel.visible, "the trip home")
	await steps(2)
	check(travel().area == GamePlaces.HEARTHFIELD, "the signpost takes the tamer to Hearthfield (%s)" % travel().area)
	travel().go_now(ID)
	await steps(4)


## A trainer in the gorge (Reed, by the trestle) spots the tamer coming near and stops it.
func a_trainer_spots() -> void:
	var life: StoryLife = screen().get_node_or_null("StoryLife") as StoryLife
	if life == null or not life.figures.has("reed"):
		check(false, "Reed stands in the gorge")
		return
	var figure: StoryFigure = life.figures["reed"]
	var reach: float = float(life.book.trainers["reed"]["spot"])
	tamer().place_at(figure.global_position + Vector3(-(reach + 3.0), 0.0, 0.0))
	await steps(10)
	check(not figure.mark.visible, "Reed does not spot the tamer far away")
	tamer().place_at(figure.global_position + Vector3(-(reach - 0.8), 0.0, 0.0))
	await until(func() -> bool: return figure.mark.visible or life.box.is_open(), "Reed to spot the tamer")
	check(figure.mark.visible or life.box.is_open(), "Reed spots the tamer near")


## Old saves, with the tamer in Shellport, put it back on its spot there.
func old_saves_come_back() -> void:
	StoryPlace.force_on = true
	for at: Vector2 in OLD_SPOTS:
		var feet: Vector3 = PlaceMaps.world(ID, at)
		var data: Dictionary = JSON.parse_string(OLD_SAVE)
		data["place"] = {"area": ID, "room": "", "x": feet.x, "y": 0.0, "z": feet.z, "yaw": 0.0}
		write(JSON.stringify(data))
		await router.go("story")
		await settle()
		await steps(4)
		var keeper: StoryPlace = screen().get_node("StoryPlace") as StoryPlace
		var there: Vector3 = tamer().global_position
		check(keeper.outcome == "restored" and travel().area == ID and Vector2(there.x - feet.x, there.z - feet.z).length() < 0.3,
				"an old save at %s comes back there (%s, in %s)" % [at, keeper.outcome, travel().area])
		router.back()
		await settle()
	StoryPlace.force_on = false
