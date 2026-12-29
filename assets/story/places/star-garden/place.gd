extends RefCounted
## The Star Garden, the last place behind a star gate, the one on the summit (GamePlaces.BEYOND, PlaceMaps.BEYOND): its whole
## data, in the world kit's keys (docs/world-kit.md) and those of a place behind a star gate: walk, start, gate, isles (the
## islands: the only ground there is), stars (where the falling star lands on each of them, in order), cosmos (the sky and
## its constellation), guardian. docs/after-the-ending.md has the idea.
##
## The one idea: a garden on six islands under the stars. A falling star waits on the first; the player walks up to it, it
## flies on and lays a road of starlight to the next island. From the last one it goes home into the sky, a constellation
## lights, and the garden's guardian lands. The stars all round close the place in.
## Spots are metres from the place's middle line (x east, -z north). Models: blender/garden_models.py.

const DIR: String = "res://assets/story/places/star-garden/"

const PLACE: Dictionary = {
	"origin": Vector3(400.0, 0.0, -200.0),
	"walk": Rect2(-19.0, -51.0, 38.0, 54.0),
	"start": Vector2(0.0, -4.9),
	"gate": {"at": Vector2(0.0, 0.0), "to": "starfall-summit"},
	"look": {
		# Lawns by starlight, small white flowers in them.
		"grass": [Color(0.09, 0.3, 0.27), Color(0.27, 0.62, 0.42), Color(0.74, 0.92, 0.6)],
		"leaves": [Color(0.1, 0.3, 0.38), Color(0.2, 0.54, 0.56), Color(0.5, 0.84, 0.76)],
		"dirt": Color(0.72, 0.68, 0.86),
		"tall_grass": Color(0.7, 1.1, 2.6),
	},
	"ground": {"second": Color(0.36, 0.36, 0.66), "second_share": 0.3, "second_size": 3.4},
	# Always the middle of a clear night, the stars as bright as a moon.
	"light": {"hour": 0.9, "ambient": Color(1.02, 0.94, 1.12), "ambient_energy": 1.35, "sun": Color(0.95, 0.95, 1.2), "sun_energy": 1.6,
			"exposure": 1.05, "saturation": 1.12, "fog": Color(0.5, 0.5, 1.1)},
	"sky": {"tint": Color(0.7, 0.7, 1.1)},
	"music": {"wild": "river_room"},
	"cosmos": {"at": Vector2(0.0, -22.0),
			# A dragon with its wings up: tail, back, neck, head, two wings.
			"figure": [Vector2(-50.0, 14.0), Vector2(-45.5, 9.5), Vector2(-38.0, 8.5), Vector2(-27.0, 10.0), Vector2(-21.5, 14.5), Vector2(-19.5, 20.0),
					Vector2(-12.5, 18.0), Vector2(-29.0, 24.5), Vector2(-34.5, 18.5), Vector2(-42.5, 22.0), Vector2(-41.0, 15.0), Vector2(-39.5, 4.0),
					Vector2(-25.0, 4.5)],
			"lines": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 4], [3, 7], [7, 8], [8, 9], [9, 10], [10, 2], [2, 11], [3, 12]]},
	"edge": "none",
	"houses": [],
	"sea": [],
	"rocks": [],
	"water": [],
	"isles": [
		{"at": Vector2(0.0, -3.4), "half": Vector2(6.6, 5.8), "seed": 0.7},
		{"at": Vector2(10.8, -13.4), "half": Vector2(5.2, 4.7), "seed": 2.2},
		{"at": Vector2(1.6, -23.6), "half": Vector2(5.4, 4.8), "seed": 3.6},
		{"at": Vector2(-11.4, -17.8), "half": Vector2(5.2, 4.9), "seed": 5.0},
		{"at": Vector2(-10.0, -31.8), "half": Vector2(5.4, 4.9), "seed": 1.3},
		{"at": Vector2(3.6, -41.0), "half": Vector2(9.2, 6.6), "seed": 4.1},
	],
	"isle_model": DIR + "isle-%d.glb",
	"stars": [Vector2(1.8, -7.2), Vector2(12.4, -14.6), Vector2(-0.4, -24.6), Vector2(-12.8, -18.8), Vector2(-10.8, -33.0), Vector2(3.4, -38.0)],
	"wild_path": [Vector2(0.0, -3.4), Vector2(10.8, -13.4), Vector2(1.6, -23.6), Vector2(-11.4, -17.8), Vector2(-10.0, -31.8), Vector2(3.6, -41.0)],
	"grass": [[Vector2(-3.8, -6.0), Vector2(3.4, 2.6)], [Vector2(9.6, -14.8), Vector2(3.2, 2.8)], [Vector2(3.4, -24.6), Vector2(3.4, 3.2)],
			[Vector2(-13.4, -17.0), Vector2(3.2, 3.2)], [Vector2(-12.0, -31.0), Vector2(3.4, 3.4)], [Vector2(8.6, -40.0), Vector2(4.6, 3.6)], [Vector2(-1.6, -40.8), Vector2(3.6, 3.4)]],
	"homes": [Vector2(-4.5, -3.3), Vector2(12.0, -12.4), Vector2(2.4, -22.2), Vector2(-10.6, -19.6), Vector2(-9.4, -30.4), Vector2(6.6, -39.4), Vector2(0.2, -40.2)],
	"pool": ["obsidraan", "drageen", "cristallord", "diamondhead"],
	"levels": Vector2i(37, 41),
	"guardian": {"titan": "crownadon", "at": Vector2(3.6, -42.0), "level": 45, "tall": 2.7, "flag": "garden_lit"},
	"landmarks": [
		{"model": DIR + "crescent.glb", "at": Vector2(3.8, -45.4), "block": Vector3(4.6, 4.0, 2.2)},
		{"model": DIR + "planet-ring.glb", "at": Vector2(26.0, -52.0), "turn": 20.0, "spin": 2.0, "scale": 2.2, "backdrop": false, "shadow": false},
		{"model": DIR + "planet-blue.glb", "at": Vector2(-34.0, -46.0), "turn": 0.0, "spin": 1.5, "scale": 1.6, "backdrop": false, "shadow": false},
		{"model": DIR + "star-motes.glb", "at": Vector2(0.0, -5.0), "spin": 4.0, "backdrop": false, "shadow": false},
		{"model": DIR + "star-motes.glb", "at": Vector2(3.0, -23.0), "turn": 90.0, "spin": -4.0, "backdrop": false, "shadow": false},
		{"model": DIR + "star-motes.glb", "at": Vector2(3.0, -40.0), "turn": 200.0, "spin": 4.0, "backdrop": false, "shadow": false},
	],
	"props": [],
	# Everything that stands here is drawn as a "tree": in its own soft shading, not the towns' ink.
	"trees": [
		{"at": Vector2(-5.0, -5.4), "kind": DIR + "moon-tree.glb", "size": 1.0, "turn": 0.0, "radius": 0.35},
		{"at": Vector2(13.6, -11.0), "kind": DIR + "moon-tree.glb", "size": 0.9, "turn": 80.0, "radius": 0.32},
		{"at": Vector2(4.6, -25.6), "kind": DIR + "moon-tree.glb", "size": 0.95, "turn": 200.0, "radius": 0.33},
		{"at": Vector2(-14.4, -15.2), "kind": DIR + "moon-tree.glb", "size": 1.0, "turn": 30.0, "radius": 0.35},
		{"at": Vector2(-13.6, -29.6), "kind": DIR + "moon-tree.glb", "size": 1.0, "turn": 140.0, "radius": 0.35},
		{"at": Vector2(10.6, -42.4), "kind": DIR + "moon-tree.glb", "size": 1.15, "turn": 60.0, "radius": 0.4},
		{"at": Vector2(10.4, -37.4), "kind": DIR + "moon-tree.glb", "size": 1.1, "turn": 250.0, "radius": 0.4},
		{"at": Vector2(-4.4, -1.2), "kind": DIR + "star-bush.glb", "size": 0.9, "turn": 40.0, "radius": 0.7},
		{"at": Vector2(11.8, -16.7), "kind": DIR + "star-bush.glb", "size": 0.85, "turn": 90.0, "radius": 0.65},
		{"at": Vector2(-1.4, -26.4), "kind": DIR + "star-bush.glb", "size": 0.85, "turn": 10.0, "radius": 0.65},
		{"at": Vector2(-9.0, -21.0), "kind": DIR + "star-bush.glb", "size": 0.85, "turn": 60.0, "radius": 0.65},
		{"at": Vector2(-9.6, -35.3), "kind": DIR + "star-bush.glb", "size": 0.9, "turn": 200.0, "radius": 0.7},
		{"at": Vector2(-0.6, -45.4), "kind": DIR + "star-bush.glb", "size": 1.0, "turn": 0.0, "radius": 0.75},
		{"at": Vector2(8.0, -45.2), "kind": DIR + "star-bush.glb", "size": 1.0, "turn": 120.0, "radius": 0.75},
		{"at": Vector2(-2.4, -7.8), "kind": DIR + "marble-urn.glb", "size": 1.0, "turn": 0.0, "radius": 0.4},
		{"at": Vector2(14.2, -15.4), "kind": DIR + "marble-urn.glb", "size": 1.0, "turn": 0.0, "radius": 0.4},
		{"at": Vector2(-0.6, -19.9), "kind": DIR + "marble-urn.glb", "size": 1.0, "turn": 0.0, "radius": 0.4},
		{"at": Vector2(-8.0, -15.0), "kind": DIR + "marble-urn.glb", "size": 1.0, "turn": 0.0, "radius": 0.4},
		{"at": Vector2(-12.4, -35.2), "kind": DIR + "marble-urn.glb", "size": 1.0, "turn": 0.0, "radius": 0.4},
		{"at": Vector2(10.6, -38.2), "kind": DIR + "marble-urn.glb", "size": 1.0, "turn": 0.0, "radius": 0.4},
		{"at": Vector2(4.8, -1.6), "kind": DIR + "telescope.glb", "size": 1.1, "turn": -20.0, "radius": 0.5},
		{"at": Vector2(-3.4, -3.6), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 0.0, "block": false},
		{"at": Vector2(5.4, -4.0), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 70.0, "block": false},
		{"at": Vector2(-0.6, -8.2), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 140.0, "block": false},
		{"at": Vector2(8.0, -12.4), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 10.0, "block": false},
		{"at": Vector2(11.6, -10.0), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 200.0, "block": false},
		{"at": Vector2(14.6, -13.0), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 90.0, "block": false},
		{"at": Vector2(5.4, -22.6), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 30.0, "block": false},
		{"at": Vector2(0.6, -27.4), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 110.0, "block": false},
		{"at": Vector2(-2.6, -23.0), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 260.0, "block": false},
		{"at": Vector2(-15.4, -18.2), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 0.0, "block": false},
		{"at": Vector2(-11.0, -14.0), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 150.0, "block": false},
		{"at": Vector2(-7.6, -18.6), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 60.0, "block": false},
		{"at": Vector2(-14.0, -32.4), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 20.0, "block": false},
		{"at": Vector2(-6.4, -30.6), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 220.0, "block": false},
		{"at": Vector2(-7.2, -34.4), "kind": DIR + "star-lilies.glb", "size": 1.0, "turn": 80.0, "block": false},
		{"at": Vector2(0.8, -36.0), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 40.0, "block": false},
		{"at": Vector2(7.4, -36.4), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 170.0, "block": false},
		{"at": Vector2(11.6, -40.4), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 300.0, "block": false},
		{"at": Vector2(-4.0, -40.4), "kind": DIR + "star-lilies.glb", "size": 1.1, "turn": 130.0, "block": false},
		{"at": Vector2(0.4, -43.8), "kind": DIR + "star-lilies.glb", "size": 1.2, "turn": 10.0, "block": false},
		{"at": Vector2(6.8, -43.4), "kind": DIR + "star-lilies.glb", "size": 1.2, "turn": 210.0, "block": false},
	],
	"cuts": [-10.0, -22.0, -34.0],
	"no_shadow": [DIR + "star-lilies.glb"],
}
