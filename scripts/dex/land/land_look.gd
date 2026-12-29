class_name LandLook
extends RefCounted
## How Glimmerland looks: one corner a type, each a field of the fights' own kind (FightStage.add_field) with its own light,
## ground, things to live among and a name. Change a colour or move a thing here; nothing else needs to know.
## The keys are FightPlaces.LOOKS' (sun, haze, ground, earth, weather, path, water, patches, tree_spots, wild_props ...), and:
##   title: what the corner is called.
##   place: whose kind of field it is (its stones and the way its grass grows).
##   marks: the landmark behind them (FightPlaces.BACKDROP_SPOTS).

## The corners, in the order one walks round.
const ORDER: Array[String] = ["nature", "water", "fire", "storm", "cosmic"]

const HEARTH: String = "res://assets/story/places/hearth/"
const SHELL: String = "res://assets/story/places/shellport/"
const CINDER: String = "res://assets/story/places/cinder-hollow/"
const GALE: String = "res://assets/story/places/galecrest/models/"
const STAR: String = "res://assets/story/places/starfall-summit/"
const PLANTS: String = "res://assets/story/plants/"
const PROPS: String = "res://assets/story/props/"

const CORNERS: Dictionary[String, Dictionary] = {
	"nature": {
		"title": "Leafy Hollow", "place": "hearthfield",
		"sun": [Color(1.0, 0.86, 0.62), 1.9, Vector3(-38.0, -48.0, 0.0)],
		"haze": Color(0.86, 0.9, 0.66),
		"ground": [Color(0.17, 0.42, 0.1), Color(0.5, 0.74, 0.2), Color(0.8, 0.78, 0.3)],
		"earth": [Color("#c9ae84"), Color("#9c8462")],
		"weather": ["petals", Color("#fff4f6"), Color("#f0a9cf")],
		"ring": Color("#f0c030"),
		"path": {"turn": 58.0, "shift": 1.6, "slope": 0.0, "bend": 1.3, "wave": 0.26, "half": 0.6, "through": true},
		"patches": [Color(0.3, 0.5, 0.2), 0.35, 2.4],
		"flowers": 1.0, "wind": 1.0,
		"tree_spots": [Vector4(-9.8, -10.5, 0.0, 1.25), Vector4(8.6, -12.5, 70.0, 1.35), Vector4(-15.0, -17.0, 140.0, 1.5),
				Vector4(14.0, -18.0, 300.0, 1.45), Vector4(-3.8, -18.5, 40.0, 1.3), Vector4(11.8, -6.0, 200.0, 1.1), Vector4(4.0, -21.0, 10.0, 1.4)],
		"wild_props": [["log", -8.8, -5.2, 60.0, 1.0], [PROPS + "sunflowers.glb", 7.6, -8.2, 0.0, 1.2],
				[PROPS + "flower-bed.glb", -6.6, -8.6, 10.0, 1.1], [SHELL + "props/stump-mushrooms.glb", 8.8, -2.6, 30.0, 1.5],
				[SHELL + "props/hollow-log.glb", 3.4, -9.4, 75.0, 1.2], [SHELL + "plants/fern-clump.glb", -9.4, -1.4, 0.0, 1.5]],
		"groves": [[SHELL + "plants/laurel.glb", [Vector4(-11.6, -8.6, 20.0, 1.2), Vector4(10.6, -9.6, 140.0, 1.3), Vector4(-6.2, -13.6, 260.0, 1.2), Vector4(6.2, -15.0, 60.0, 1.2)]],
				[GALE + "flowers-lace.glb", [Vector4(-8.0, -11.0, 0.0, 1.3), Vector4(9.8, -4.6, 90.0, 1.2), Vector4(-11.0, -3.4, 200.0, 1.3)]],
				[STAR + "rhodo-old.glb", [Vector4(-7.4, -15.4, 0.0, 1.2), Vector4(9.2, -16.4, 120.0, 1.3)]],
				[SHELL + "plants/fern-clump.glb", [Vector4(-10.6, -6.2, 40.0, 1.5), Vector4(9.9, -11.4, 200.0, 1.6), Vector4(5.0, -11.6, 0.0, 1.3)]]],
		"woods": {"kinds": [GALE + "oak.glb", SHELL + "plants/sycamore.glb"], "under": [SHELL + "plants/laurel.glb", SHELL + "plants/rhododendron.glb", SHELL + "plants/fern-clump.glb", STAR + "rhodo-sprig.glb"], "back": [PLANTS + "far-green.glb"], "count": 21, "near": 24.0, "size": 1.2},
		"marks": [HEARTH + "deer-arch.glb"],
	},
	"water": {
		"title": "Bubble Brook", "place": "shellport",
		"sun": [Color(1.0, 0.97, 0.88), 2.0, Vector3(-42.0, -40.0, 0.0)],
		"haze": Color(0.72, 0.9, 0.95),
		"ground": [Color(0.18, 0.44, 0.28), Color(0.5, 0.74, 0.42), Color(0.86, 0.82, 0.58)],
		"earth": [Color(0.86, 0.78, 0.6), Color(0.68, 0.6, 0.46)],
		"weather": ["bubbles", Color(0.8, 0.95, 1.0), Color(1.0, 1.0, 1.0)],
		"ring": Color(0.27, 0.78, 0.85),
		"path": {"turn": 0.0, "shift": 0.2, "slope": 0.0, "bend": 0.2, "wave": 0.3, "half": 0.75, "kind": "planks",
				"colours": [Color(0.72, 0.54, 0.36), Color(0.5, 0.34, 0.23)]},
		"water": {"turn": 88.0, "shift": 9.6, "slope": 0.0, "bend": 0.7, "wave": 0.2, "half": 2.5,
				"colours": [Color(0.38, 0.8, 0.86), Color(0.06, 0.38, 0.55)]},
		"patches": [Color(0.86, 0.8, 0.58), 0.3, 3.0],
		"flowers": 0.4, "wind": 0.9,
		"tree_spots": [Vector4(-15.5, -16.0, 20.0, 1.3), Vector4(12.5, -19.0, 130.0, 1.4), Vector4(4.0, -20.0, 60.0, 1.2)],
		"wild_props": [["reeds", -7.4, -6.6, 0.0, 1.3], ["reeds", 6.4, -7.0, 120.0, 1.2], ["reeds", -10.4, -5.4, 240.0, 1.1],
				["reeds", 10.6, -6.0, 60.0, 1.3], [SHELL + "plants/sycamore-lean.glb", -10.0, -14.6, 330.0, 1.2],
				[SHELL + "props/river-rocks.glb", -4.2, -7.2, 20.0, 1.3], [SHELL + "props/mossy-boulder.glb", 8.8, -4.2, 140.0, 1.2],
				[SHELL + "props/heron-fountain.glb", -8.8, -2.2, 40.0, 1.5], [SHELL + "plants/fern-clump.glb", 9.6, -1.4, 0.0, 1.4]],
		"groves": [[SHELL + "plants/laurel.glb", [Vector4(-13.0, -11.0, 20.0, 1.3), Vector4(13.6, -10.6, 140.0, 1.3), Vector4(-4.6, -13.6, 260.0, 1.1), Vector4(5.4, -13.0, 60.0, 1.1)]],
				[SHELL + "plants/fern-clump.glb", [Vector4(-7.0, -12.2, 40.0, 1.5), Vector4(9.6, -12.4, 200.0, 1.5), Vector4(-10.4, -3.4, 0.0, 1.4)]],
				[STAR + "fir-full.glb", [Vector4(-5.0, -17.5, 0.0, 1.2), Vector4(8.2, -16.5, 90.0, 1.1)]],
				[GALE + "flowers-chicory.glb", [Vector4(-6.4, -5.0, 0.0, 1.2), Vector4(7.6, -5.4, 90.0, 1.2), Vector4(10.4, -3.0, 200.0, 1.2)]]],
		"woods": {"kinds": [STAR + "fir-full.glb", STAR + "fir-slim.glb", SHELL + "plants/sycamore.glb"], "under": [SHELL + "plants/laurel.glb", SHELL + "plants/rhododendron.glb", SHELL + "plants/fern-clump.glb", STAR + "rhodo-sprig.glb"], "back": [PLANTS + "far-pine.glb", PLANTS + "far-pine.glb", PLANTS + "far-green.glb"], "count": 21, "near": 24.0, "size": 1.2},
		"marks": [SHELL + "landmarks/bandstand.glb"],
	},
	"fire": {
		"title": "Ember Camp", "place": "cinder-hollow",
		"sun": [Color(1.0, 0.7, 0.44), 1.9, Vector3(-24.0, -58.0, 0.0)],
		"haze": Color(0.9, 0.62, 0.44),
		"ground": [Color(0.4, 0.33, 0.13), Color(0.72, 0.6, 0.27), Color(0.88, 0.68, 0.36)],
		"earth": [Color(0.5, 0.29, 0.21), Color(0.32, 0.18, 0.15)],
		"weather": ["embers", Color(1.0, 0.66, 0.24), Color(0.95, 0.4, 0.14)],
		"ring": Color(1.0, 0.55, 0.2),
		"path": {"turn": 100.0, "shift": 1.0, "slope": 0.0, "bend": 1.8, "wave": 0.24, "half": 1.0, "through": true},
		"patches": [Color(0.46, 0.25, 0.16), 0.45, 2.6],
		"flowers": 0.15, "wind": 0.7,
		"tree_spots": [],
		"groves": [[CINDER + "trees/maple.glb", [Vector4(-13.0, -14.0, 30.0, 1.1), Vector4(6.4, -18.0, 200.0, 1.1)]],
				[CINDER + "trees/oak.glb", [Vector4(13.6, -16.0, 80.0, 1.1), Vector4(-6.6, -18.6, 140.0, 1.1)]],
				[GALE + "sumac.glb", [Vector4(-11.4, -10.6, 0.0, 1.2), Vector4(12.4, -11.6, 120.0, 1.2)]],
				[GALE + "flowers-goldenrod.glb", [Vector4(-8.0, -4.4, 0.0, 1.2), Vector4(7.8, -6.6, 90.0, 1.3), Vector4(-7.4, -11.6, 200.0, 1.3), Vector4(9.8, -2.0, 30.0, 1.1)]]],
		"leaf_tint": Color(0.6, 0.6, 0.56),
		"woods": {"kinds": [CINDER + "trees/hickory.glb", CINDER + "trees/oak.glb", CINDER + "trees/pine-dark.glb", CINDER + "trees/pine-dark.glb", CINDER + "trees/pine-dark.glb"], "under": [GALE + "sumac.glb", SHELL + "plants/fern-clump.glb"], "back": [PLANTS + "far-pine.glb", PLANTS + "far-pine.glb", PLANTS + "far-orange.glb", PLANTS + "far-gold.glb"], "count": 21, "near": 24.0, "size": 1.1},
		"wild_props": [["rock-big", -9.0, -6.4, 20.0, 1.5], ["rock-big", 10.2, -8.6, 140.0, 1.4], ["rock-small", 8.6, -2.6, 110.0, 1.6],
				["rock-big", -13.0, -10.6, 75.0, 1.7], [CINDER + "props/brazier.glb", 5.4, -9.2, 0.0, 1.0],
				[CINDER + "props/fire-ring.glb", -6.4, -9.0, 0.0, 1.5], [CINDER + "props/log-seat.glb", -8.6, -8.6, 60.0, 1.2],
				[CINDER + "props/log-seat.glb", -4.4, -10.2, 330.0, 1.2], [CINDER + "props/camp-lantern.glb", 9.6, -5.0, 0.0, 1.0],
				[CINDER + "props/tent.glb", 9.4, -12.6, 330.0, 1.1]],
		"marks": [CINDER + "landmarks/cinderpup-statue.glb"],
	},
	"storm": {
		"title": "Windy Hill", "place": "galecrest",
		"sun": [Color(1.0, 0.94, 0.84), 1.8, Vector3(-46.0, -30.0, 0.0)],
		"haze": Color(0.66, 0.76, 0.92),
		"ground": [Color(0.15, 0.36, 0.24), Color(0.38, 0.62, 0.36), Color(0.76, 0.76, 0.42)],
		"earth": [Color(0.62, 0.55, 0.44), Color(0.46, 0.4, 0.33)],
		"weather": ["leaves", Color(0.98, 0.82, 0.3), Color(0.9, 0.9, 0.55)],
		"ring": Color(0.07, 0.77, 1.0),
		"path": {"turn": 72.0, "shift": 1.4, "slope": 0.0, "bend": 1.5, "wave": 0.2, "half": 0.6, "through": true},
		"patches": [Color(0.62, 0.66, 0.3), 0.4, 3.4],
		"flowers": 0.5, "wind": 2.4,
		"tree_spots": [],
		"groves": [[GALE + "oak.glb", [Vector4(-15.0, -17.0, 140.0, 1.1), Vector4(16.0, -15.0, 300.0, 1.1)]],
				[GALE + "pine-bent.glb", [Vector4(-5.4, -17.6, 200.0, 1.1), Vector4(12.4, -18.4, 40.0, 1.2)]],
				[STAR + "fir-young.glb", [Vector4(-12.4, -10.0, 0.0, 1.2), Vector4(4.6, -14.6, 120.0, 1.1)]],
				[GALE + "flowers-chicory.glb", [Vector4(-6.6, -6.4, 0.0, 1.3), Vector4(9.6, -6.4, 90.0, 1.3), Vector4(3.4, -10.6, 200.0, 1.2)]],
				[GALE + "flowers-goldenrod.glb", [Vector4(-10.4, -7.6, 0.0, 1.3), Vector4(6.8, -12.0, 60.0, 1.2), Vector4(10.4, -2.4, 180.0, 1.2)]]],
		"woods": {"kinds": [GALE + "oak.glb", STAR + "fir-full.glb", STAR + "fir-slim.glb"], "under": [SHELL + "plants/laurel.glb", SHELL + "plants/rhododendron.glb", STAR + "fir-young.glb"], "back": [PLANTS + "far-pine.glb", PLANTS + "far-green.glb"], "count": 21, "near": 25.0, "size": 1.05},
		"wild_props": [[GALE + "lightning-tree.glb", -9.6, -11.5, 20.0, 1.1], [GALE + "whirligig-red.glb", 8.4, -4.6, 0.0, 1.3],
				[GALE + "whirligig-blue.glb", -8.6, -4.0, 0.0, 1.3], [GALE + "whirligig-red.glb", -4.6, -9.6, 0.0, 1.2],
				[GALE + "storm-glass-big.glb", 6.2, -9.0, 0.0, 1.5], [GALE + "storm-glass-big.glb", -12.6, -6.8, 140.0, 1.3],
				[GALE + "limestone-shelf.glb", 11.4, -8.6, 70.0, 1.0],
				[GALE + "pine-bent.glb", 5.6, -17.0, 0.0, 1.2]],
		"marks": [GALE + "windpump.glb"],
	},
	"cosmic": {
		"title": "Starry Step", "place": "starfall-summit",
		"sun": [Color(0.86, 0.86, 1.0), 1.7, Vector3(-40.0, -50.0, 0.0)],
		"haze": Color(0.66, 0.6, 0.94),
		"ground": [Color(0.2, 0.24, 0.42), Color(0.42, 0.5, 0.66), Color(0.72, 0.62, 0.78)],
		"earth": [Color(0.5, 0.46, 0.62), Color(0.34, 0.3, 0.46)],
		"weather": ["stars", Color(0.85, 0.85, 1.0), Color(1.0, 0.95, 0.6)],
		"ring": Color(0.86, 0.72, 1.0),
		"path": {"turn": 3.0, "shift": 0.0, "slope": 0.0, "bend": 0.9, "wave": 0.34, "half": 0.7, "kind": "slabs",
				"colours": [Color(0.72, 0.72, 0.88), Color(0.48, 0.48, 0.66)]},
		"patches": [Color(0.4, 0.36, 0.62), 0.4, 2.4],
		"flowers": 0.2, "wind": 1.2,
		"sky": [Color(0.09, 0.07, 0.3), Color(0.3, 0.22, 0.58), Color(0.78, 0.6, 0.86)],
		"tree_spots": [],
		"groves": [[STAR + "fir-full.glb", [Vector4(-13.8, -14.6, 0.0, 1.0), Vector4(12.0, -17.0, 90.0, 1.0)]],
				[STAR + "fir-young.glb", [Vector4(-11.2, -12.0, 40.0, 1.2), Vector4(12.8, -11.0, 200.0, 1.2), Vector4(6.2, -16.4, 120.0, 1.3), Vector4(-5.8, -16.6, 0.0, 1.2)]],
				[STAR + "rhodo-blush.glb", [Vector4(-7.6, -12.6, 10.0, 1.2)]], [STAR + "rhodo-dome.glb", [Vector4(8.0, -13.4, 340.0, 1.2)]],
				[STAR + "rhodo-catawba.glb", [Vector4(-9.8, -4.0, 0.0, 1.3), Vector4(5.6, -11.2, 120.0, 1.2), Vector4(-5.4, -10.4, 240.0, 1.2), Vector4(10.4, -6.6, 60.0, 1.3)]]],
		"leaf_tint": Color(0.62, 0.66, 1.0),
		"woods": {"kinds": [STAR + "fir-full.glb", STAR + "fir-slim.glb", STAR + "fir-slim.glb"], "under": [STAR + "fir-young.glb", STAR + "rhodo-catawba.glb"], "back": [PLANTS + "far-pine.glb"], "count": 21, "near": 22.0, "size": 1.0},
		"wild_props": [[STAR + "rock-outcrop.glb", -9.6, -8.2, 30.0, 1.1], [STAR + "rock-outcrop.glb", 11.6, -9.0, 160.0, 1.1],
				[STAR + "stone-lantern.glb", -3.4, -8.6, 0.0, 1.5], [STAR + "stone-lantern.glb", 3.6, -8.6, 0.0, 1.5],
				[STAR + "armillary.glb", 8.8, -4.0, 0.0, 1.5],
				[STAR + "cloud-bank.glb", 11.0, -42.0, 0.0, 2.0], [STAR + "cloud-bank.glb", -22.0, -40.0, 200.0, 2.0],
				[STAR + "cloud-bank.glb", 27.0, -40.0, 165.0, 2.0]],
		"marks": [STAR + "summit-arch.glb"],
	},
}


static func of(type: String) -> Dictionary:
	return CORNERS.get(type, CORNERS["nature"])


static func title(type: String) -> String:
	return str(of(type)["title"])
