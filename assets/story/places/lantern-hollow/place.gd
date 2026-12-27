extends RefCounted
## Lantern Hollow, the small place behind the star gate in Whisper Meadow (GamePlaces.BEYOND, PlaceMaps.BEYOND):
## its whole data, in the world kit's keys (docs/world-kit.md) and those of a place behind a star gate:
## walk (all the ground there is, a Rect2 from the origin), start (where the tamer steps out of the gate), gate (the
## arch home), lanterns (the lantern flowers to light: [spot, turned]), guardian (the big titan that wakes when all
## of them shine). docs/after-the-ending.md has the idea.
##
## The one idea: a wood where it is always evening, lit by what grows in it. The player brings the light: every lantern
## flower they walk up to stays lit, until the old tree's guardian wakes. No hedge or wall: thickets and
## dark trees close it in, and the light simply ends there.
## Spots are metres from the place's middle line (x east, -z north). Models: blender/hollow_models.py.

const DIR: String = "res://assets/story/places/lantern-hollow/"
const SHELL: String = "res://assets/story/places/shellport/"

const PLACE: Dictionary = {
	"origin": Vector3(0.0, 0.0, -400.0),
	"walk": Rect2(-15.0, -33.0, 30.0, 35.0),
	"start": Vector2(0.0, -4.9),
	"gate": {"at": Vector2(0.0, 0.0), "to": "hearthfield"},
	"look": {
		"grass": [Color(0.09, 0.27, 0.27), Color(0.2, 0.47, 0.38), Color(0.36, 0.5, 0.56)],
		"leaves": [Color(0.09, 0.22, 0.27), Color(0.14, 0.36, 0.36), Color(0.26, 0.54, 0.48)],
		"dirt": Color(0.42, 0.37, 0.5),
		"tall_grass": Color(0.3, 0.78, 1.0),
	},
	"ground": {"second": Color(0.3, 0.24, 0.48), "second_share": 0.34, "second_size": 5.0},
	# Always the first hour of the night: the glow and the pools of light are its look.
	"light": {"hour": 0.8, "ambient": Color(0.95, 0.98, 1.05), "ambient_energy": 1.05, "sun": Color(0.92, 0.95, 1.1), "sun_energy": 1.25,
			"exposure": 1.0, "saturation": 1.08, "fog": Color(0.85, 0.75, 1.15)},
	"sky": {"tint": Color(0.95, 0.85, 1.1)},
	"music": {"wild": "river_room"},
	"ambient": [{"sound": "peepers", "volume": 0.22}, {"sound": "river", "volume": 0.16, "at": Vector2(7.0, -15.5), "reach": 5.0}],
	"edge": {"model": DIR + "thicket.glb", "step": 3.1, "toon": false},
	"houses": [],
	"sea": [],
	"rocks": [],
	"wild_path": [Vector2(0.0, -4.4), Vector2(1.2, -8.0), Vector2(-1.8, -12.4), Vector2(-2.6, -17.0), Vector2(0.0, -21.0), Vector2(0.2, -25.0)],
	"water": [[Vector2(7.2, -15.6), 3.5]],
	"grass": [[Vector2(-9.6, -14.6), Vector2(5.5, 5.0)], [Vector2(10.6, -7.6), Vector2(5.0, 4.0)], [Vector2(-6.2, -27.6), Vector2(5.5, 4.0)],
			[Vector2(11.4, -28.4), Vector2(4.6, 4.6)]],
	"homes": [Vector2(-5.4, -6.4), Vector2(2.6, -18.8), Vector2(-6.0, -22.6), Vector2(5.6, -9.0), Vector2(-12.2, -28.0), Vector2(6.6, -27.4)],
	"pool": ["boulderback", "thornbeast", "rooktan", "voltjaw"],
	"levels": Vector2i(31, 35),
	"lanterns": [[Vector2(4.6, -5.4), -20.0], [Vector2(-10.6, -8.6), 25.0], [Vector2(12.4, -13.4), -30.0], [Vector2(-10.8, -20.6), 30.0],
			[Vector2(9.0, -23.2), -15.0]],
	"guardian": {"titan": "grovecolossus", "at": Vector2(0.2, -24.6), "level": 38, "tall": 2.3, "flag": "hollow_lit"},
	"landmarks": [
		{"model": DIR + "lantern-tree.glb", "at": Vector2(0.0, -30.4), "block": Vector3(3.2, 7.0, 2.8)},
		{"model": DIR + "fireflies.glb", "at": Vector2(-6.0, -9.0), "spin": 7.0, "backdrop": false},
		{"model": DIR + "fireflies.glb", "at": Vector2(7.0, -15.0), "turn": 80.0, "spin": -5.0, "backdrop": false},
		{"model": DIR + "fireflies.glb", "at": Vector2(-7.0, -23.0), "turn": 200.0, "spin": 6.0, "backdrop": false},
		{"model": DIR + "fireflies.glb", "at": Vector2(4.0, -25.0), "turn": 130.0, "spin": -8.0, "backdrop": false},
	],
	"props": [
		# Mushrooms: big blue ones in corners, small rose ones by the way.
		{"model": DIR + "moon-cap.glb", "at": Vector2(-4.6, -3.0), "turn": 30.0, "block": Vector3(1.5, 1.4, 1.0)},
		{"model": DIR + "moon-cap.glb", "at": Vector2(-13.0, -12.6), "turn": 200.0, "scale": 1.35, "block": Vector3(1.6, 1.4, 1.1)},
		{"model": DIR + "moon-cap.glb", "at": Vector2(12.6, -18.6), "turn": 120.0, "scale": 1.25, "block": Vector3(1.6, 1.4, 1.1)},
		{"model": DIR + "moon-cap.glb", "at": Vector2(-13.2, -24.4), "turn": 80.0, "scale": 1.1, "block": Vector3(1.5, 1.4, 1.0)},
		{"model": DIR + "moon-cap.glb", "at": Vector2(5.0, -30.6), "turn": 310.0, "scale": 1.2, "block": Vector3(1.6, 1.4, 1.1)},
		{"model": DIR + "moon-cap.glb", "at": Vector2(3.0, -12.4), "turn": 160.0, "scale": 0.8, "block": Vector3(1.4, 1.4, 1.0)},
		[DIR + "rose-cap.glb", Vector2(2.6, -3.4), 0.0, 1.1], [DIR + "rose-cap.glb", Vector2(-3.4, -8.8), 70.0, 1.3],
		[DIR + "rose-cap.glb", Vector2(-4.8, -14.8), 150.0, 1.0], [DIR + "rose-cap.glb", Vector2(3.0, -21.6), 220.0, 1.3],
		[DIR + "rose-cap.glb", Vector2(-2.6, -28.4), 40.0, 1.4], [DIR + "rose-cap.glb", Vector2(11.4, -4.2), 300.0, 1.2],
		[DIR + "rose-cap.glb", Vector2(-12.4, -4.6), 20.0, 1.4], [DIR + "rose-cap.glb", Vector2(-9.0, -24.6), 260.0, 1.0],
		# The gate builders' old stones.
		{"model": DIR + "old-stone.glb", "at": Vector2(-3.6, -5.6), "turn": 12.0, "block": Vector3(0.9, 1.9, 0.6)},
		{"model": DIR + "old-stone.glb", "at": Vector2(-4.6, -19.4), "turn": 24.0, "block": Vector3(0.9, 1.9, 0.6)},
		{"model": DIR + "old-stone.glb", "at": Vector2(3.4, -24.0), "turn": -18.0, "block": Vector3(0.9, 1.9, 0.6)},
		# Stones with a star along the way, and to the flowers off it.
		[DIR + "star-stone.glb", Vector2(0.3, -5.6), 10.0], [DIR + "step-stone.glb", Vector2(1.0, -7.4), 40.0], [DIR + "step-stone.glb", Vector2(0.3, -9.4), 80.0],
		[DIR + "star-stone.glb", Vector2(-1.0, -11.2), 20.0], [DIR + "step-stone.glb", Vector2(-2.0, -13.2), 60.0], [DIR + "step-stone.glb", Vector2(-2.3, -15.4), 0.0],
		[DIR + "star-stone.glb", Vector2(-2.3, -17.6), 35.0], [DIR + "step-stone.glb", Vector2(-1.0, -19.6), 75.0], [DIR + "star-stone.glb", Vector2(0.1, -21.8), 15.0],
		[DIR + "step-stone.glb", Vector2(-5.0, -11.0), 15.0], [DIR + "step-stone.glb", Vector2(-7.0, -10.2), 55.0], [DIR + "star-stone.glb", Vector2(-8.8, -9.4), 5.0],
		[DIR + "step-stone.glb", Vector2(3.0, -20.0), 15.0], [DIR + "step-stone.glb", Vector2(5.0, -21.2), 50.0], [DIR + "star-stone.glb", Vector2(7.0, -22.4), 30.0],
		# Bushes that step out of the thicket, so the edge is no straight line.
		{"model": DIR + "bush.glb", "at": Vector2(-13.9, -1.0), "turn": 224.2, "scale": 1.22, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(-13.6, -10.2), "turn": 286.3, "scale": 1.32, "block": Vector3(1.5, 1.2, 1.3)},
		{"model": DIR + "bush.glb", "at": Vector2(-14.0, -15.6), "turn": 266.4, "scale": 1.31, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(-13.4, -21.8), "turn": 10.4, "scale": 1.08, "block": Vector3(1.5, 1.2, 1.3)},
		{"model": DIR + "bush.glb", "at": Vector2(-13.8, -27.0), "turn": 339.6, "scale": 1.17, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(13.9, -1.9), "turn": 324.3, "scale": 0.91, "block": Vector3(1.5, 1.2, 1.3)},
		{"model": DIR + "bush.glb", "at": Vector2(13.6, -5.6), "turn": 168.9, "scale": 0.97, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(14.0, -9.9), "turn": 195.8, "scale": 1.14, "block": Vector3(1.5, 1.2, 1.3)},
		{"model": DIR + "bush.glb", "at": Vector2(13.5, -15.6), "turn": 4.7, "scale": 0.96, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(13.9, -20.6), "turn": 100.6, "scale": 1.31, "block": Vector3(1.5, 1.2, 1.3)},
		{"model": DIR + "bush.glb", "at": Vector2(13.6, -24.0), "turn": 275.7, "scale": 0.93, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(-9.6, -31.9), "turn": 287.0, "scale": 0.92, "block": Vector3(1.5, 1.2, 1.3)},
		{"model": DIR + "bush.glb", "at": Vector2(-5.6, -32.0), "turn": 222.3, "scale": 0.91, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(8.6, -31.8), "turn": 0.6, "scale": 1.29, "block": Vector3(1.5, 1.2, 1.3)},
		{"model": DIR + "bush.glb", "at": Vector2(-11.0, 0.7), "turn": 75.4, "scale": 0.96, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(-5.4, 0.9), "turn": 353.7, "scale": 1.29, "block": Vector3(1.5, 1.2, 1.3)},
		{"model": DIR + "bush.glb", "at": Vector2(4.6, 0.8), "turn": 104.1, "scale": 1.33, "block": Vector3(1.5, 1.2, 1.3)}, {"model": DIR + "bush.glb", "at": Vector2(9.0, 1.0), "turn": 194.1, "scale": 1.19, "block": Vector3(1.5, 1.2, 1.3)},
		# On the water.
		[DIR + "water-lantern.glb", Vector2(6.2, -14.6), 0.0, 1.2], [DIR + "water-lantern.glb", Vector2(8.6, -16.4), 100.0, 1.0],
		[DIR + "water-lantern.glb", Vector2(7.4, -17.2), 200.0, 0.8], [DIR + "water-lantern.glb", Vector2(8.6, -13.8), 280.0, 0.9],
		# Night flowers and ferns.
		[DIR + "moon-flowers.glb", Vector2(-6.6, -4.2), 0.0, 1.1], [DIR + "moon-flowers.glb", Vector2(7.4, -3.2), 60.0, 1.2],
		[DIR + "moon-flowers.glb", Vector2(2.6, -15.6), 120.0, 1.0], [DIR + "moon-flowers.glb", Vector2(-6.4, -18.4), 200.0, 1.2],
		[DIR + "moon-flowers.glb", Vector2(11.6, -10.4), 250.0, 1.0], [DIR + "moon-flowers.glb", Vector2(-9.0, -30.6), 30.0, 1.2],
		[DIR + "moon-flowers.glb", Vector2(6.0, -25.4), 300.0, 1.0], [DIR + "moon-flowers.glb", Vector2(-13.2, -17.4), 90.0, 1.1],
		[DIR + "moon-flowers.glb", Vector2(12.6, -22.0), 140.0, 1.1],
		[SHELL + "plants/fern-clump.glb", Vector2(3.8, -13.8), 0.0, 1.1, Color(0.4, 0.85, 1.0)], [SHELL + "plants/fern-clump.glb", Vector2(10.6, -18.4), 90.0, 1.2, Color(0.4, 0.85, 1.0)],
		[SHELL + "plants/fern-clump.glb", Vector2(-3.6, -26.2), 40.0, 1.2, Color(0.4, 0.85, 1.0)], [SHELL + "plants/fern-clump.glb", Vector2(-12.8, -7.0), 130.0, 1.3, Color(0.4, 0.85, 1.0)],
		[SHELL + "plants/fern-clump.glb", Vector2(13.0, -25.2), 200.0, 1.2, Color(0.4, 0.85, 1.0)], [SHELL + "plants/fern-clump.glb", Vector2(-8.0, -1.4), 260.0, 1.3, Color(0.4, 0.85, 1.0)],
		[SHELL + "plants/fern-clump.glb", Vector2(9.4, -0.6), 310.0, 1.3, Color(0.4, 0.85, 1.0)],
	],
	"trees": [
		# The wood past the thickets, thick enough that nothing shows behind it; two at each northern corner stand inside.
		{"at": Vector2(-13.2, -31.4), "kind": DIR + "night-tree.glb", "size": 0.95, "radius": 0.8}, {"at": Vector2(13.4, -31.8), "kind": DIR + "night-tree.glb", "size": 1.0, "radius": 0.8},
		{"at": Vector2(-17.6, -28.0), "kind": DIR + "night-tree.glb", "size": 1.25}, {"at": Vector2(-18.4, -22.6), "kind": DIR + "night-tree.glb", "size": 1.1},
		{"at": Vector2(-17.4, -17.0), "kind": DIR + "night-tree.glb", "size": 1.3}, {"at": Vector2(-18.6, -11.4), "kind": DIR + "night-tree.glb", "size": 1.15},
		{"at": Vector2(-17.6, -5.6), "kind": DIR + "night-tree.glb", "size": 1.25}, {"at": Vector2(-18.4, 0.2), "kind": DIR + "night-tree.glb", "size": 1.1},
		{"at": Vector2(17.6, -28.4), "kind": DIR + "night-tree.glb", "size": 1.2}, {"at": Vector2(18.6, -22.8), "kind": DIR + "night-tree.glb", "size": 1.3},
		{"at": Vector2(17.5, -17.2), "kind": DIR + "night-tree.glb", "size": 1.1}, {"at": Vector2(18.5, -11.6), "kind": DIR + "night-tree.glb", "size": 1.25},
		{"at": Vector2(17.6, -6.0), "kind": DIR + "night-tree.glb", "size": 1.15}, {"at": Vector2(18.4, -0.2), "kind": DIR + "night-tree.glb", "size": 1.25},
		{"at": Vector2(-14.0, -36.6), "kind": DIR + "night-tree.glb", "size": 1.3}, {"at": Vector2(-8.4, -36.0), "kind": DIR + "night-tree.glb", "size": 1.15},
		{"at": Vector2(-2.6, -37.4), "kind": DIR + "night-tree.glb", "size": 1.35}, {"at": Vector2(3.4, -37.0), "kind": DIR + "night-tree.glb", "size": 1.25},
		{"at": Vector2(9.0, -36.2), "kind": DIR + "night-tree.glb", "size": 1.2}, {"at": Vector2(14.6, -36.8), "kind": DIR + "night-tree.glb", "size": 1.3},
		{"at": Vector2(-23.0, -25.0), "kind": DIR + "night-tree.glb", "size": 1.4}, {"at": Vector2(-23.4, -14.4), "kind": DIR + "night-tree.glb", "size": 1.35},
		{"at": Vector2(-23.0, -4.0), "kind": DIR + "night-tree.glb", "size": 1.4}, {"at": Vector2(23.2, -25.6), "kind": DIR + "night-tree.glb", "size": 1.35},
		{"at": Vector2(23.4, -14.8), "kind": DIR + "night-tree.glb", "size": 1.4}, {"at": Vector2(23.0, -4.4), "kind": DIR + "night-tree.glb", "size": 1.35},
		{"at": Vector2(-11.0, -42.0), "kind": DIR + "night-tree.glb", "size": 1.45}, {"at": Vector2(0.4, -43.0), "kind": DIR + "night-tree.glb", "size": 1.5},
		{"at": Vector2(11.6, -42.4), "kind": DIR + "night-tree.glb", "size": 1.45},
	],
	"cuts": [-9.0, -21.0],
	"no_shadow": [DIR + "night-tree.glb", DIR + "thicket.glb", DIR + "bush.glb", DIR + "rose-cap.glb", DIR + "step-stone.glb", DIR + "star-stone.glb", DIR + "water-lantern.glb", DIR + "moon-flowers.glb"],
}
