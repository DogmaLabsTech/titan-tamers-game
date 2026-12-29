extends RefCounted
## Ember Deep, the small place behind the star gate on the mountain trail (GamePlaces.BEYOND, PlaceMaps.BEYOND): its whole
## data, in the world kit's keys (docs/world-kit.md) and those of a place behind a star gate: walk, start, gate, crystals
## (each great crystal's groove, corner by corner, its seat last), lava (the river each one cools: its middle and half its
## width), guardian. docs/after-the-ending.md has the idea.
##
## The one idea: a cave deep in the mountain, three slow rivers of lava across it. Before each stands a great warm crystal
## in a groove: the player leans on it and it slides to its seat, turns to ice, and the river sets to stone they can cross.
## Columns of basalt close it in.
## Spots are metres from the place's middle line (x east, -z north). Models: blender/ember_models.py.

const DIR: String = "res://assets/story/places/ember-deep/"

const PLACE: Dictionary = {
	"origin": Vector3(400.0, 0.0, 0.0),
	"walk": Rect2(-15.0, -42.0, 30.0, 44.0),
	"start": Vector2(0.0, -4.9),
	"gate": {"at": Vector2(0.0, 0.0), "to": "cinder-hollow"},
	"look": {
		# Warm ash and dark stone.
		"grass": [Color(0.3, 0.17, 0.22), Color(0.5, 0.29, 0.3), Color(0.66, 0.42, 0.34)],
		"leaves": [Color(0.42, 0.1, 0.14), Color(0.72, 0.24, 0.16), Color(0.95, 0.5, 0.2)],
		"dirt": Color(0.62, 0.44, 0.42),
		"tall_grass": Color(2.4, 0.62, 0.5),
	},
	"ground": {"sand": true, "second": Color(0.3, 0.19, 0.28), "second_share": 0.36, "second_size": 4.4},
	# Always dark outside: the light is the lava's and the crystals'.
	"light": {"hour": 0.9, "ambient": Color(1.25, 0.86, 0.9), "ambient_energy": 1.25, "sun": Color(1.25, 0.8, 0.62), "sun_energy": 1.25,
			"exposure": 1.05, "saturation": 1.08, "fog": Color(1.35, 0.7, 0.6)},
	"sky": {"tint": Color(1.1, 0.75, 0.75)},
	"music": {"wild": "forge_wild"},
	"ambient": [{"sound": "river", "volume": 0.16, "at": Vector2(0.0, -12.6), "reach": 9.0}],
	"edge": {"model": DIR + "deep-wall.glb", "step": 3.2, "toon": false, "vary": true},
	"houses": [],
	"sea": [],
	"rocks": [],
	"water": [],
	"wild_path": [Vector2(0.0, -4.4), Vector2(1.2, -9.0), Vector2(-0.6, -14.8), Vector2(-1.8, -19.2), Vector2(0.4, -24.8), Vector2(2.8, -29.0), Vector2(0.0, -35.6)],
	"grass": [[Vector2(-10.0, -8.0), Vector2(4.6, 3.8)], [Vector2(11.2, -6.0), Vector2(4.4, 3.8)], [Vector2(-10.4, -17.4), Vector2(4.6, 3.6)],
			[Vector2(9.6, -26.8), Vector2(4.4, 3.6)], [Vector2(-9.8, -37.2), Vector2(4.8, 4.2)], [Vector2(10.0, -36.8), Vector2(4.8, 4.2)]],
	"homes": [Vector2(7.6, -10.0), Vector2(-6.6, -17.6), Vector2(8.6, -19.4), Vector2(7.6, -26.2), Vector2(-6.8, -36.4), Vector2(6.8, -36.4)],
	"pool": ["magmaw", "blazehound", "rockceen"],
	"levels": Vector2i(32, 36),
	"crystals": [
		[Vector2(-5.0, -6.2), Vector2(-5.0, -9.7)],
		[Vector2(8.6, -16.4), Vector2(2.6, -16.4), Vector2(2.6, -19.5)],
		[Vector2(-9.8, -25.2), Vector2(-9.8, -27.0), Vector2(-0.4, -27.0), Vector2(-0.4, -28.5)],
	],
	"lava": [[-12.6, 1.5], [-22.4, 1.5], [-31.4, 1.5]],
	"guardian": {"titan": "emberclaw", "at": Vector2(0.0, -36.0), "level": 40, "tall": 2.4, "flag": "deep_calm"},
	"landmarks": [
		{"model": DIR + "heart-crystal.glb", "at": Vector2(0.0, -40.4), "block": Vector3(6.6, 5.0, 2.4)},
		{"model": DIR + "sparks.glb", "at": Vector2(-3.0, -10.0), "spin": 4.0, "backdrop": false, "shadow": false},
		{"model": DIR + "sparks.glb", "at": Vector2(4.0, -21.0), "turn": 120.0, "spin": -5.0, "backdrop": false, "shadow": false},
		{"model": DIR + "sparks.glb", "at": Vector2(-1.0, -32.0), "turn": 240.0, "spin": 4.0, "backdrop": false, "shadow": false},
	],
	"props": [
		{"model": DIR + "crystal-cart.glb", "at": Vector2(6.0, -3.0), "turn": 24.0, "block": Vector3(1.8, 1.4, 1.2)},
	],
	# The cave itself and all that grows in it (a "tree" is drawn in its own soft shading).
	"trees": [
		{"at": Vector2(0.0, 0.0), "kind": DIR + "cavern.glb", "size": 1.0, "turn": 0.0, "block": false},
		{"at": Vector2(-6.4, -2.6), "kind": DIR + "columns.glb", "size": 0.95, "turn": 20.0, "radius": 1.05},
		{"at": Vector2(9.6, -3.0), "kind": DIR + "columns.glb", "size": 1.05, "turn": 160.0, "radius": 1.1},
		{"at": Vector2(5.2, -8.0), "kind": DIR + "columns.glb", "size": 0.85, "turn": 80.0, "radius": 0.95},
		{"at": Vector2(-12.6, -6.0), "kind": DIR + "columns.glb", "size": 1.15, "turn": 200.0, "radius": 1.2},
		{"at": Vector2(-12.4, -15.6), "kind": DIR + "columns.glb", "size": 1.0, "turn": 40.0, "radius": 1.1},
		{"at": Vector2(11.8, -19.2), "kind": DIR + "columns.glb", "size": 1.05, "turn": 300.0, "radius": 1.1},
		{"at": Vector2(-6.4, -20.0), "kind": DIR + "columns.glb", "size": 0.85, "turn": 130.0, "radius": 0.95},
		{"at": Vector2(4.6, -25.0), "kind": DIR + "columns.glb", "size": 0.8, "turn": 10.0, "radius": 0.9},
		{"at": Vector2(12.4, -28.8), "kind": DIR + "columns.glb", "size": 1.05, "turn": 250.0, "radius": 1.1},
		{"at": Vector2(-12.8, -29.0), "kind": DIR + "columns.glb", "size": 1.0, "turn": 70.0, "radius": 1.1},
		{"at": Vector2(-5.6, -34.6), "kind": DIR + "columns.glb", "size": 0.9, "turn": 220.0, "radius": 1.0},
		{"at": Vector2(5.8, -34.4), "kind": DIR + "columns.glb", "size": 0.9, "turn": 110.0, "radius": 1.0},
		{"at": Vector2(12.4, -39.6), "kind": DIR + "columns.glb", "size": 1.2, "turn": 330.0, "radius": 1.25},
		{"at": Vector2(-12.6, -40.0), "kind": DIR + "columns.glb", "size": 1.2, "turn": 30.0, "radius": 1.25},
		{"at": Vector2(-2.8, -8.6), "kind": DIR + "ember-crystals.glb", "size": 1.0, "turn": 0.0, "radius": 0.55},
		{"at": Vector2(11.4, -9.6), "kind": DIR + "ember-crystals.glb", "size": 1.15, "turn": 90.0, "radius": 0.6},
		{"at": Vector2(-9.4, -14.8), "kind": DIR + "ember-crystals.glb", "size": 1.0, "turn": 200.0, "radius": 0.55},
		{"at": Vector2(5.4, -19.8), "kind": DIR + "ember-crystals.glb", "size": 1.0, "turn": 40.0, "radius": 0.55},
		{"at": Vector2(-3.0, -24.6), "kind": DIR + "ember-crystals.glb", "size": 0.95, "turn": 150.0, "radius": 0.55},
		{"at": Vector2(8.0, -29.2), "kind": DIR + "ember-crystals.glb", "size": 1.1, "turn": 10.0, "radius": 0.6},
		{"at": Vector2(-8.6, -33.6), "kind": DIR + "ember-crystals.glb", "size": 1.0, "turn": 110.0, "radius": 0.55},
		{"at": Vector2(8.8, -40.2), "kind": DIR + "ember-crystals.glb", "size": 1.2, "turn": 250.0, "radius": 0.65},
		{"at": Vector2(3.0, -3.4), "kind": DIR + "violet-crystals.glb", "size": 1.0, "turn": 30.0, "radius": 0.5},
		{"at": Vector2(-10.8, -10.4), "kind": DIR + "violet-crystals.glb", "size": 1.1, "turn": 160.0, "radius": 0.55},
		{"at": Vector2(12.4, -15.4), "kind": DIR + "violet-crystals.glb", "size": 1.1, "turn": 70.0, "radius": 0.55},
		{"at": Vector2(-5.4, -14.9), "kind": DIR + "violet-crystals.glb", "size": 1.0, "turn": 280.0, "radius": 0.5},
		{"at": Vector2(-13.0, -24.8), "kind": DIR + "violet-crystals.glb", "size": 1.1, "turn": 200.0, "radius": 0.55},
		{"at": Vector2(10.6, -33.6), "kind": DIR + "violet-crystals.glb", "size": 1.05, "turn": 20.0, "radius": 0.5},
		{"at": Vector2(-7.6, -40.4), "kind": DIR + "violet-crystals.glb", "size": 1.2, "turn": 120.0, "radius": 0.6},
		{"at": Vector2(8.2, -7.2), "kind": DIR + "lava-pot.glb", "size": 1.0, "turn": 0.0, "radius": 1.25},
		{"at": Vector2(-8.6, -19.2), "kind": DIR + "lava-pot.glb", "size": 1.0, "turn": 120.0, "radius": 1.25},
		{"at": Vector2(11.6, -24.8), "kind": DIR + "lava-pot.glb", "size": 1.0, "turn": 240.0, "radius": 1.25},
		{"at": Vector2(-11.6, -34.4), "kind": DIR + "lava-pot.glb", "size": 1.1, "turn": 60.0, "radius": 1.35},
		{"at": Vector2(-3.0, -4.0), "kind": DIR + "fire-ferns.glb", "size": 1.1, "turn": 0.0, "block": false},
		{"at": Vector2(6.6, -5.2), "kind": DIR + "fire-ferns.glb", "size": 1.1, "turn": 60.0, "block": false},
		{"at": Vector2(2.4, -9.8), "kind": DIR + "fire-ferns.glb", "size": 1.2, "turn": 120.0, "block": false},
		{"at": Vector2(-8.0, -9.6), "kind": DIR + "fire-ferns.glb", "size": 1.2, "turn": 200.0, "block": false},
		{"at": Vector2(-2.4, -15.2), "kind": DIR + "fire-ferns.glb", "size": 1.1, "turn": 40.0, "block": false},
		{"at": Vector2(9.4, -14.8), "kind": DIR + "fire-ferns.glb", "size": 1.2, "turn": 250.0, "block": false},
		{"at": Vector2(0.6, -19.6), "kind": DIR + "fire-ferns.glb", "size": 1.2, "turn": 300.0, "block": false},
		{"at": Vector2(-11.4, -19.8), "kind": DIR + "fire-ferns.glb", "size": 1.2, "turn": 80.0, "block": false},
		{"at": Vector2(7.0, -24.6), "kind": DIR + "fire-ferns.glb", "size": 1.1, "turn": 20.0, "block": false},
		{"at": Vector2(-6.8, -28.8), "kind": DIR + "fire-ferns.glb", "size": 1.2, "turn": 160.0, "block": false},
		{"at": Vector2(2.8, -34.0), "kind": DIR + "fire-ferns.glb", "size": 1.1, "turn": 0.0, "block": false},
		{"at": Vector2(-3.0, -33.8), "kind": DIR + "fire-ferns.glb", "size": 1.1, "turn": 90.0, "block": false},
		{"at": Vector2(6.6, -38.4), "kind": DIR + "fire-ferns.glb", "size": 1.3, "turn": 30.0, "block": false},
		{"at": Vector2(-5.4, -38.8), "kind": DIR + "fire-ferns.glb", "size": 1.3, "turn": 210.0, "block": false},
	],
	"cuts": [-12.0, -24.0, -34.0],
	"no_shadow": [DIR + "cavern.glb", DIR + "deep-wall.glb", DIR + "fire-ferns.glb", DIR + "lava-pot.glb"],
}
