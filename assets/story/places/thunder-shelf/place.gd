extends RefCounted
## Thunder Shelf, the small place behind the star gate on the ridge (GamePlaces.BEYOND, PlaceMaps.BEYOND): its whole data,
## in the world kit's keys (docs/world-kit.md) and those of a place behind a star gate: walk, start, gate, isles (the
## rocks that float: the only ground there is), winds (the wind stones: where each one's ring lies and where it sets the
## tamer down), storm (the clouds below and round it), guardian. docs/after-the-ending.md has the idea.
##
## The one idea: six rocks float in a thunderstorm. A wind stone stands at each one's edge: walk up to it, its wheel
## wakes, and the wind carries the player through the air to the next rock, and back again whenever they like. The storm
## itself closes the place in.
## Spots are metres from the place's middle line (x east, -z north). Models: blender/shelf_models.py.

const DIR: String = "res://assets/story/places/thunder-shelf/"

const PLACE: Dictionary = {
	"origin": Vector3(-400.0, 0.0, -200.0),
	"walk": Rect2(-17.0, -46.0, 34.0, 49.0),
	"start": Vector2(0.0, -4.9),
	"gate": {"at": Vector2(0.0, 0.0), "to": "galecrest"},
	"look": {
		# Short grass combed flat by the wind, slate between it.
		"grass": [Color(0.14, 0.3, 0.33), Color(0.34, 0.58, 0.5), Color(0.62, 0.7, 0.52)],
		"leaves": [Color(0.12, 0.3, 0.3), Color(0.24, 0.48, 0.44), Color(0.5, 0.7, 0.56)],
		"dirt": Color(0.5, 0.46, 0.58),
		"tall_grass": Color(0.42, 0.85, 2.6),
	},
	"ground": {"second": Color(0.42, 0.4, 0.54), "second_share": 0.34, "second_size": 3.6},
	# Always late in a stormy afternoon, the sun low under the clouds.
	"light": {"hour": 0.71, "ambient": Color(0.92, 0.88, 1.12), "ambient_energy": 1.05, "sun": Color(1.0, 0.86, 0.74), "sun_energy": 1.0,
			"exposure": 1.0, "saturation": 1.08, "fog": Color(0.8, 0.74, 1.05)},
	"sky": {"tint": Color(0.72, 0.62, 0.92), "clouds": Color(0.72, 0.62, 0.86)},
	"music": {"wild": "thunder_wild"},
	"ambient": [{"sound": "wind", "volume": 0.5}],
	"storm": {"level": -7.0, "banks": Vector2(33.0, 40.0)},
	"edge": "none",
	"houses": [],
	"sea": [],
	"rocks": [],
	"water": [],
	"isles": [
		{"at": Vector2(0.0, -3.4), "half": Vector2(6.8, 5.8), "seed": 0.4},
		{"at": Vector2(9.4, -14.6), "half": Vector2(5.4, 4.6), "seed": 1.9},
		{"at": Vector2(-6.4, -16.4), "half": Vector2(6.0, 5.0), "seed": 3.1},
		{"at": Vector2(-10.0, -29.4), "half": Vector2(5.0, 4.8), "seed": 4.4},
		{"at": Vector2(8.6, -27.4), "half": Vector2(5.6, 4.9), "seed": 5.6},
		{"at": Vector2(0.0, -39.6), "half": Vector2(8.4, 5.9), "seed": 0.9},
	],
	"isle_model": DIR + "isle-%d.glb",
	"winds": [
		[Vector2(2.6, -6.4), Vector2(8.4, -12.4)],
		[Vector2(6.8, -14.4), Vector2(-2.6, -16.8)],
		[Vector2(-7.8, -18.8), Vector2(-9.2, -26.8)],
		[Vector2(-7.2, -30.0), Vector2(5.2, -28.4)],
		[Vector2(7.4, -29.8), Vector2(4.4, -37.0)],
	],
	"wild_path": [Vector2(0.0, -4.4), Vector2(9.4, -14.6), Vector2(-6.4, -16.4), Vector2(-10.0, -29.4), Vector2(8.6, -27.4), Vector2(0.0, -39.6)],
	"grass": [[Vector2(-3.6, -5.6), Vector2(3.6, 3.0)], [Vector2(11.4, -15.4), Vector2(3.6, 3.6)], [Vector2(-9.0, -15.4), Vector2(3.8, 3.8)],
			[Vector2(-11.8, -30.6), Vector2(3.6, 3.6)], [Vector2(10.8, -26.0), Vector2(3.8, 3.4)]],
	"homes": [Vector2(11.6, -13.4), Vector2(-9.4, -17.0), Vector2(-10.6, -28.0), Vector2(9.4, -25.0), Vector2(-4.4, -37.6), Vector2(4.8, -40.0)],
	"pool": ["skarn", "voltjaw", "galeforce"],
	"levels": Vector2i(32, 36),
	"guardian": {"titan": "stormzilla", "at": Vector2(-0.6, -39.4), "level": 39, "tall": 2.4, "flag": "shelf_awake"},
	"landmarks": [
		{"model": DIR + "storm-spire.glb", "at": Vector2(-0.4, -43.4), "block": Vector3(6.0, 4.0, 2.2)},
		{"model": DIR + "drift-rocks.glb", "at": Vector2(1.6, -21.6), "spin": 1.2, "scale": 0.5, "backdrop": true, "shadow": false},
		{"model": DIR + "drift-rocks.glb", "at": Vector2(-15.4, -7.0), "turn": 120.0, "spin": -0.9, "scale": 0.8, "backdrop": true, "shadow": false},
		{"model": DIR + "drift-rocks.glb", "at": Vector2(18.6, -36.0), "turn": 200.0, "spin": 0.8, "backdrop": true, "shadow": false},
	],
	"props": [],
	# Everything that stands here is drawn as a "tree": in its own soft shading, not the towns' ink.
	"trees": [
		{"at": Vector2(-5.0, -2.2), "kind": DIR + "storm-crystal.glb", "size": 1.0, "turn": 0.0, "radius": 0.55},
		{"at": Vector2(12.8, -17.2), "kind": DIR + "storm-crystal.glb", "size": 1.0, "turn": 90.0, "radius": 0.55},
		{"at": Vector2(-3.2, -13.6), "kind": DIR + "storm-crystal.glb", "size": 0.9, "turn": 200.0, "radius": 0.55},
		{"at": Vector2(-8.6, -32.8), "kind": DIR + "storm-crystal.glb", "size": 1.0, "turn": 40.0, "radius": 0.55},
		{"at": Vector2(5.4, -24.8), "kind": DIR + "storm-crystal.glb", "size": 1.0, "turn": 150.0, "radius": 0.55},
		{"at": Vector2(-5.6, -36.4), "kind": DIR + "storm-crystal.glb", "size": 1.2, "turn": 10.0, "radius": 0.55},
		{"at": Vector2(3.6, -42.6), "kind": DIR + "storm-crystal.glb", "size": 1.2, "turn": 110.0, "radius": 0.55},
		{"at": Vector2(-2.9, -0.4), "kind": DIR + "wind-flags.glb", "size": 1.0, "turn": 0.0, "block": false},
		{"at": Vector2(2.6, -0.9), "kind": DIR + "wind-flags.glb", "size": 1.0, "turn": 12.0, "block": false},
		{"at": Vector2(8.0, -18.0), "kind": DIR + "wind-flags.glb", "size": 1.0, "turn": -8.0, "block": false},
		{"at": Vector2(-2.4, -19.4), "kind": DIR + "wind-flags.glb", "size": 1.0, "turn": 6.0, "block": false},
		{"at": Vector2(5.4, -31.0), "kind": DIR + "wind-flags.glb", "size": 1.0, "turn": 4.0, "block": false},
		{"at": Vector2(-1.6, -8.0), "kind": DIR + "cloud-flowers.glb", "size": 1.2, "turn": 0.0, "block": false},
		{"at": Vector2(5.4, -3.6), "kind": DIR + "cloud-flowers.glb", "size": 1.1, "turn": 80.0, "block": false},
		{"at": Vector2(-5.4, -4.4), "kind": DIR + "cloud-flowers.glb", "size": 1.1, "turn": 200.0, "block": false},
		{"at": Vector2(9.8, -17.6), "kind": DIR + "cloud-flowers.glb", "size": 1.2, "turn": 30.0, "block": false},
		{"at": Vector2(5.4, -12.4), "kind": DIR + "cloud-flowers.glb", "size": 1.1, "turn": 140.0, "block": false},
		{"at": Vector2(-6.0, -12.4), "kind": DIR + "cloud-flowers.glb", "size": 1.2, "turn": 60.0, "block": false},
		{"at": Vector2(-4.8, -20.2), "kind": DIR + "cloud-flowers.glb", "size": 1.1, "turn": 250.0, "block": false},
		{"at": Vector2(-6.4, -26.6), "kind": DIR + "cloud-flowers.glb", "size": 1.1, "turn": 100.0, "block": false},
		{"at": Vector2(-12.4, -32.6), "kind": DIR + "cloud-flowers.glb", "size": 1.2, "turn": 300.0, "block": false},
		{"at": Vector2(8.4, -23.4), "kind": DIR + "cloud-flowers.glb", "size": 1.2, "turn": 10.0, "block": false},
		{"at": Vector2(12.6, -27.4), "kind": DIR + "cloud-flowers.glb", "size": 1.1, "turn": 170.0, "block": false},
		{"at": Vector2(-2.4, -35.0), "kind": DIR + "cloud-flowers.glb", "size": 1.3, "turn": 40.0, "block": false},
		{"at": Vector2(2.6, -35.0), "kind": DIR + "cloud-flowers.glb", "size": 1.2, "turn": 220.0, "block": false},
		{"at": Vector2(7.0, -38.6), "kind": DIR + "cloud-flowers.glb", "size": 1.2, "turn": 0.0, "block": false},
		{"at": Vector2(4.6, -1.0), "kind": DIR + "pillars.glb", "size": 0.9, "turn": 30.0, "radius": 1.0},
		{"at": Vector2(12.4, -12.2), "kind": DIR + "pillars.glb", "size": 0.9, "turn": 200.0, "radius": 1.0},
		{"at": Vector2(-10.4, -18.8), "kind": DIR + "pillars.glb", "size": 0.8, "turn": 80.0, "radius": 1.0},
		{"at": Vector2(-12.6, -27.0), "kind": DIR + "pillars.glb", "size": 0.85, "turn": 300.0, "radius": 1.0},
		{"at": Vector2(11.8, -29.6), "kind": DIR + "pillars.glb", "size": 0.9, "turn": 140.0, "radius": 1.0},
		{"at": Vector2(-6.6, -41.0), "kind": DIR + "pillars.glb", "size": 1.0, "turn": 60.0, "radius": 1.0},
		{"at": Vector2(6.2, -41.4), "kind": DIR + "pillars.glb", "size": 1.0, "turn": 240.0, "radius": 1.0},
		{"at": Vector2(-3.0, -7.8), "kind": DIR + "wind-tree.glb", "size": 0.95, "turn": 0.0, "radius": 0.3},
		{"at": Vector2(9.0, -10.8), "kind": DIR + "wind-tree.glb", "size": 0.9, "turn": 10.0, "radius": 0.3},
		{"at": Vector2(-11.2, -15.2), "kind": DIR + "wind-tree.glb", "size": 1.05, "turn": -8.0, "radius": 0.3},
		{"at": Vector2(-13.8, -29.4), "kind": DIR + "wind-tree.glb", "size": 0.95, "turn": 6.0, "radius": 0.3},
		{"at": Vector2(12.8, -25.2), "kind": DIR + "wind-tree.glb", "size": 0.9, "turn": -12.0, "radius": 0.3},
		{"at": Vector2(-7.4, -38.2), "kind": DIR + "wind-tree.glb", "size": 1.05, "turn": 4.0, "radius": 0.3},
	],
	"cuts": [-10.0, -23.0, -34.0],
	"no_shadow": [DIR + "cloud-flowers.glb", DIR + "wind-flags.glb", DIR + "storm-crystal.glb"],
}
