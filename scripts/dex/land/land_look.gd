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
				[SHELL + "plants/hemlock.glb", -5.0, -17.5, 0.0, 1.3], [SHELL + "plants/hemlock.glb", 8.2, -16.5, 90.0, 1.25],
				[SHELL + "props/river-rocks.glb", -4.2, -7.2, 20.0, 1.3], [SHELL + "props/mossy-boulder.glb", 8.8, -4.2, 140.0, 1.2],
				[SHELL + "props/heron-fountain.glb", -8.8, -2.2, 40.0, 1.5], [SHELL + "plants/fern-clump.glb", 9.6, -1.4, 0.0, 1.4]],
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
		"tree_spots": [Vector4(-13.5, -14.5, 30.0, 1.2), Vector4(13.5, -16.5, 80.0, 1.3)],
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
		"tree_spots": [Vector4(-15.0, -18.0, 140.0, 1.3), Vector4(17.0, -15.0, 300.0, 1.2)],
		"wild_props": [[GALE + "lightning-tree.glb", -9.6, -11.5, 20.0, 1.1], [GALE + "whirligig-red.glb", 8.4, -4.6, 0.0, 1.3],
				[GALE + "whirligig-blue.glb", -8.6, -4.0, 0.0, 1.3], [GALE + "whirligig-red.glb", -4.6, -9.6, 0.0, 1.2],
				[GALE + "storm-glass-big.glb", 6.2, -9.0, 0.0, 1.5], [GALE + "storm-glass-big.glb", -12.6, -6.8, 140.0, 1.3],
				[GALE + "limestone-shelf.glb", 11.4, -8.6, 70.0, 1.0], [GALE + "sumac.glb", 10.4, -13.0, 40.0, 1.2],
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
		"tree_spots": [Vector4(-16.5, -19.5, 0.0, 1.1)],
		"wild_props": [[STAR + "rock-outcrop.glb", -9.6, -8.2, 30.0, 1.1], [STAR + "rock-outcrop.glb", 11.6, -9.0, 160.0, 1.1],
				[STAR + "rhodo-blush.glb", -7.6, -12.6, 10.0, 1.2], [STAR + "rhodo-dome.glb", 8.0, -13.4, 340.0, 1.2],
				[STAR + "stone-lantern.glb", -3.4, -8.6, 0.0, 1.5], [STAR + "stone-lantern.glb", 3.6, -8.6, 0.0, 1.5],
				[STAR + "armillary.glb", 8.8, -4.0, 0.0, 1.5], [STAR + "fir-flagged.glb", 15.0, -13.0, 15.0, 1.0],
				[STAR + "cloud-bank.glb", 10.5, -30.0, 0.0, 1.5], [STAR + "cloud-bank.glb", -21.0, -25.0, 200.0, 1.4],
				[STAR + "cloud-bank.glb", 18.0, -26.0, 165.0, 1.6]],
		"marks": [STAR + "summit-arch.glb"],
	},
}


static func of(type: String) -> Dictionary:
	return CORNERS.get(type, CORNERS["nature"])


static func title(type: String) -> String:
	return str(of(type)["title"])
