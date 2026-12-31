class_name PeopleLooks
extends RefCounted
## Who looks like what: every person of the story (data/story/, GameGyms.MEMBERS) gets one of the townsfolk's models
## (scripts/story/blender/build_folk.py) with a skin, hair and clothes of their own, painted by PeoplePaint. The opening
## film's people have models of their own (scripts/story/blender/build_people.py).
## The person's colour in the data ("tint") is their main piece of clothing. Someone who is not in LOOKS gets a
## look by their name, always the same one: a kid for the data's model "tamer", a grown-up for "healer".

const DIR: String = "res://assets/story/folk/"
const KIDS: Array[String] = ["boy", "bob_girl", "curls_boy", "braids_girl", "crop_boy", "waves_girl", "curtains_boy", "girl", "cap_boy", "puffs_girl"]
const GROWN_UPS: Array[String] = ["beard_man", "bun_lady", "neat_man", "short_lady", "wave_lady"]
## The part that takes the person's colour, where it is not the top: dungarees, a pinafore, a cap and its sleeves.
const MAIN: Dictionary[String, String] = {
	"bob_girl": "bottom", "puffs_girl": "bottom", "cap_boy": "extra", "knit_grandpa": "bottom",
}
## What is made of the main piece's own cloth beside it, and how much darker: a cardigan's edge, a jumper's cuffs.
const WITH_MAIN: Dictionary[String, Array] = {
	"curtains_boy": ["trim", 0.0], "wave_lady": ["trim", 0.0], "snow_grandpa": ["trim", 0.25], "bun_granny": ["trim", 0.25],
}
## Who is there when Story Mode opens: their models are read ahead (StoryAhead).
const FIRST_TOWN: Array[String] = ["rowan", "bramble", "tinker", "wisp", "thistle", "puddle", "clover", "gravel", "gym_fern", "gym_moss"]
## Who goes without the hat their place gives its people (StoryLife.people_look): it would hide their face, their hair says
## more about them, or their model wears a cap of its own.
const BAREHEADED: Array[String] = ["tuck", "skye", "breeze", "gusty", "kite", "reed"]
## Kids are not all one size: each person's own, up to so much (a share) more or less than their model.
const SIZES: Dictionary[String, float] = {"kid": 0.05, "grown": 0.015}
## The middle of each model's head (m) and its size beside the tamer's (folk_people.py, Person), for hats.
const HEADS: Dictionary[String, Vector2] = {
	"girl": Vector2(1.412, 1.033), "bob_girl": Vector2(1.304, 1.055),
	"puffs_girl": Vector2(1.304, 1.010), "waves_girl": Vector2(1.426, 1.030),
	"braids_girl": Vector2(1.408, 1.100), "boy": Vector2(1.411, 1.048),
	"curls_boy": Vector2(1.297, 1.000), "crop_boy": Vector2(1.338, 1.016),
	"curtains_boy": Vector2(1.425, 1.021), "cap_boy": Vector2(1.384, 1.106),
	"bun_lady": Vector2(1.563, 1.000), "short_lady": Vector2(1.591, 0.995),
	"wave_lady": Vector2(1.633, 1.018), "beard_man": Vector2(1.647, 1.100),
	"neat_man": Vector2(1.687, 1.047), "snow_grandpa": Vector2(1.491, 1.039),
	"knit_grandpa": Vector2(1.560, 1.019), "bun_granny": Vector2(1.423, 1.008),
	"curl_granny": Vector2(1.471, 1.049),
}
## The places' hats were made round the tamer's head: its middle (m); at the default place their origin lies
## HAT_TOP over it. A place given with a hat counts from the middle of the data's model's head (HAT_FROM).
const HAT_HEAD: float = 1.45
const HAT_TOP: float = 0.15
const HAT_FROM: Dictionary[String, float] = {"tamer": 1.45, "healer": 1.566, "leader": 1.566}
## A hat placed nearer than this (m) to the head's middle is a hat round the head: it sits right on it.
const HAT_NEAR: float = 0.05

const SKINS: Dictionary[String, Color] = {
	"fair": Color("f4c6a6"), "peach": Color("e9ae86"), "honey": Color("d99a6c"), "tan": Color("c4875a"), "brown": Color("a06a44"), "deep": Color("7c4e33"),
}
const HAIRS: Dictionary[String, Color] = {
	"black": Color("2a1f1f"), "dark": Color("4a2d1e"), "chestnut": Color("7a4526"), "ginger": Color("bf6a30"), "straw": Color("d8a54e"), "white": Color("ece6da"), "silver": Color("d2d0d2"),
}
## Person id: [model, skin, hair, the bottom's colour ("" the model's own), {other parts: colour, "wears": what they have on
## of the things their model offers to choose from (PeoplePaint.CHOICES)}]. bun_lady's hair_b closes under the chin like a beard: nobody wears it.
const LOOKS: Dictionary[String, Array] = {
	"rowan": ["snow_grandpa", "peach", "white", "5a5f6a", {}],
	"bramble": ["boy", "honey", "dark", "8a6a44", {"shoes": "c9702e", "socks": "c9b48c"}],
	"tinker": ["curtains_boy", "brown", "black", "a86a34", {"shoes": "e8e0d0", "extra": "2f2a30", "wears": ["hat"]}],
	"wisp": ["waves_girl", "fair", "straw", "", {"extra": "f0c05a", "shoes": "5a3d2e", "wears": ["hair_b"]}],
	"professor": ["neat_man", "tan", "dark", "3b3f55", {}],
	"class_a": ["boy", "deep", "black", "5a4a6e", {}],
	"class_b": ["waves_girl", "peach", "straw", "", {}],
	"class_c": ["curtains_boy", "honey", "ginger", "4a5a5e", {}],
	"class_d": ["braids_girl", "tan", "black", "3e3a70", {"extra": "f2d06a"}],
	"thistle": ["bun_granny", "fair", "silver", "4f6a4a", {"wears": ["back"]}],
	"juno": ["girl", "peach", "ginger", "3f5478", {"extra": "3f8f8a", "shoes": "3f8f8a", "socks": "2f3450", "wears": ["shawl"]}],
	"puddle": ["cap_boy", "fair", "ginger", "8a5638", {"shoes": "d9a23c", "wears": ["back"]}],
	"clover": ["braids_girl", "peach", "chestnut", "c9a25a", {"extra": "f0b63c", "shoes": "6a4a34", "socks": "f0e2c4", "wears": ["back"]}],
	"gravel": ["crop_boy", "deep", "black", "3a4a34", {"under": "c8503a", "extra": "f3ead6", "wears": ["bag"]}],
	"pinch": ["crop_boy", "peach", "dark", "3f424f", {"under": "8f95aa", "extra": "3f424f", "shoes": "2c2e38"}],
	"lull": ["girl", "honey", "black", "3f3a55", {"extra": "3f3a55", "shoes": "2c2838", "socks": "8f86aa", "wears": ["hair_b"]}],
	"whist": ["neat_man", "tan", "dark", "34323f", {"under": "8f95aa", "shoes": "2c2e38", "wears": ["hair_b", "scarf"]}],
	"tiptoe": ["beard_man", "peach", "dark", "3a3d4a", {"shoes": "f0a8c0", "socks": "f6eedd", "wears": ["hair_b"]}],
	"quell": ["bun_lady", "fair", "silver", "3d3a4e", {"extra": "e8e6f0", "shoes": "2c2e38"}],
	"bean": ["braids_girl", "fair", "ginger", "3f6f8f", {"extra": "f0c030", "shoes": "f0c030", "socks": "fbf6ea"}],
	"nell": ["bob_girl", "brown", "black", "", {"top": "3a4a7e", "trim": "3a4a7e", "shoes": "e8745a", "wears": ["hair_b", "scarf"]}],
	"gus": ["cap_boy", "tan", "straw", "4a5a6e", {"top": "f0c05a", "shoes": "f6eedd", "wears": ["hair_b", "shawl", "bag"]}],
	"bo": ["curls_boy", "peach", "ginger", "4a4a5a", {"shoes": "8a6fae", "socks": "fbf6ea", "wears": ["hair_b"]}],
	"pim": ["neat_man", "honey", "dark", "f0ead8", {"under": "fbf6ea", "shoes": "4a3a34", "wears": ["bag"]}],
	"shelly": ["bob_girl", "tan", "black", "", {"top": "fbf6ea", "trim": "fbf6ea", "shoes": "3fa09a"}],
	"nets": ["snow_grandpa", "brown", "silver", "2f4f7a", {"under": "c8463a", "wears": ["bag"]}],
	"kip": ["boy", "honey", "ginger", "3f6f8f", {"shoes": "f6eedd", "wears": ["hair_b"]}],
	"coral": ["braids_girl", "deep", "black", "3fa09a", {"extra": "f0e2c4", "shoes": "f0e2c4", "socks": "fbf6ea", "wears": ["shawl"]}],
	"reed": ["cap_boy", "honey", "chestnut", "5f7a4a", {"shoes": "8a5638", "wears": ["hair_b", "back", "scarf"]}],
	"sizzle": ["bun_lady", "tan", "black", "4a2a26", {"extra": "b8322a", "wears": ["scarf"]}],
	"cole": ["curls_boy", "fair", "dark", "8a5c3c", {"shoes": "5a4a44", "socks": "d8cfc0", "wears": ["hair_b", "shawl", "bag"]}],
	"pip": ["crop_boy", "brown", "black", "5a4a6e", {"under": "e8e0d0", "shoes": "4a3a5a", "wears": ["back", "scarf"]}],
	"toasty": ["curl_granny", "peach", "white", "8a4a40", {"extra": "f0d8a8", "wears": ["hair_b", "back"]}],
	"flint": ["boy", "tan", "dark", "4e4640", {"shoes": "8a4a34", "wears": ["bag"]}],
	"ashley": ["braids_girl", "fair", "ginger", "3f5f4a", {"extra": "7c9a4a", "shoes": "7a4f32", "socks": "7c9a4a", "wears": ["hair_b"]}],
	"dot": ["bun_lady", "fair", "straw", "8a6a3e", {"extra": "fbf6ea"}],
	"breeze": ["puffs_girl", "deep", "black", "", {"extra": "f0c05a", "socks": "f0c05a", "shoes": "d9574a", "wears": ["hair_b", "bag"]}],
	"tuck": ["curtains_boy", "tan", "black", "b06a3a", {"shoes": "d9574a", "extra": "3a3a44", "wears": ["scarf"]}],
	"kite": ["braids_girl", "peach", "chestnut", "2f7f8a", {"under": "f2d06a", "extra": "f2d06a", "shoes": "6a5a9a", "socks": "f6eedd", "wears": ["bag"]}],
	"skye": ["waves_girl", "honey", "dark", "", {"extra": "f08a6a", "shoes": "f0ead8", "wears": ["back"]}],
	"gusty": ["cap_boy", "fair", "ginger", "e8dcc0", {"top": "5a5fb8", "shoes": "e8c25a", "wears": ["shawl"]}],
	"lumi": ["wave_lady", "brown", "black", "3e3a70", {"shoes": "4a3a5a", "wears": ["bag"]}],
	"comet": ["curls_boy", "deep", "black", "4a4a86", {"shoes": "8f6bff", "socks": "fbf6ea", "wears": ["shawl"]}],
	"nova": ["puffs_girl", "honey", "dark", "", {"top": "3e3a70", "extra": "6a5aa8", "socks": "6a5aa8", "shoes": "4a4a86", "wears": ["hair_b", "back"]}],
	"orbit": ["snow_grandpa", "honey", "silver", "2a2d4e", {"under": "4a4490", "wears": ["back"]}],
	"astra": ["braids_girl", "brown", "black", "3e3a70", {"extra": "f2d06a", "shoes": "4a3a5a", "socks": "f2d06a"}],
	"vega": ["curtains_boy", "deep", "black", "8f3f6a", {"shoes": "f0c05a", "extra": "f0c05a", "wears": ["shawl"]}],
	"wick": ["knit_grandpa", "brown", "white", "", {"top": "e8dcc4", "trim": "e8dcc4", "extra": "3e4a6e", "shoes": "4a3a34", "wears": ["back", "hat"]}],
	"tansy": ["bob_girl", "honey", "black", "", {"top": "fbf1dc", "trim": "fbf1dc", "shoes": "f0c05a", "wears": ["bag"]}],
	"ebb": ["curl_granny", "brown", "silver", "2f6f86", {"extra": "fbf6ea", "wears": ["bag"]}],
	"flo": ["waves_girl", "fair", "ginger", "", {"extra": "3f7f9a", "shoes": "3f7f9a", "wears": ["hair_b", "scarf", "bag"]}],
	"nim": ["beard_man", "deep", "silver", "3f4a6e", {"shoes": "5a4a3c", "socks": "8a93b0", "wears": ["back"]}],
	"dash": ["curls_boy", "peach", "black", "2f3f6e", {"shoes": "f0c05a", "wears": ["bag"]}],
	"garnet": ["short_lady", "tan", "black", "4a5a3a", {"under": "3fa09a", "shoes": "7a4f32", "wears": ["bag", "hat"]}],
	"smudge": ["puffs_girl", "honey", "chestnut", "", {"extra": "f0a03c", "socks": "f0a03c", "shoes": "4a3a5a", "wears": ["hair_b"]}],
	"twyla": ["bun_granny", "deep", "silver", "2a2550", {"under": "f0c05a", "extra": "f0c05a", "wears": ["hair_b", "hat"]}],
	"orin": ["girl", "tan", "black", "f3ead6", {"extra": "8f6bff", "shoes": "8f6bff", "socks": "5a4a9a", "wears": ["hair_b", "bag"]}],
	"posy": ["bun_lady", "peach", "ginger", "3f5478", {"extra": "fff3d6", "shoes": "5b86c9", "wears": ["back"]}],
	"gym_fern": ["bob_girl", "honey", "chestnut", "", {}],
	"gym_moss": ["beard_man", "tan", "dark", "", {"wears": ["shawl", "bag"]}],
	"gym_finn": ["curls_boy", "peach", "straw", "", {"wears": ["back"]}],
	"gym_pearl": ["short_lady", "fair", "black", "", {"under": "1f4f8a", "wears": ["scarf", "bag"]}],
	"gym_rusty": ["cap_boy", "peach", "ginger", "", {"extra": "3f3338"}],
	"gym_saffron": ["wave_lady", "brown", "black", "", {}],
	"gym_windy": ["short_lady", "honey", "straw", "", {"under": "f3cf5e", "wears": ["shawl"]}],
	"gym_bolt": ["crop_boy", "deep", "black", "", {"wears": ["hair_b", "back"]}],
	"gym_stella": ["girl", "tan", "black", "", {"extra": "f3cf5e"}],
	"gym_leo": ["neat_man", "fair", "chestnut", "", {"wears": ["shawl"]}],
}
## The gyms' leaders, the healer and Benny in his shop: each a model of their own, in clothes of their own
## (scripts/story/blender/folk_leaders.py).
const LEADERS: Array[String] = ["hazel", "marlo", "bram", "wren", "sol"]
const HEALER: String = "healer"
const BENNY: String = "benny"


## The model `id` has ("boy", "grandma", ...); model_id is the data's ("tamer" or "healer").
static func model_of(id: String, model_id: String) -> String:
	var known: Array = _look(id)
	if not known.is_empty():
		return known[0]
	var among: Array[String] = GROWN_UPS if model_id == "healer" else KIDS
	return among[_number(id) % among.size()]


static func path_of(model: String) -> String:
	return DIR + model + ".glb"


## How much bigger or smaller `id` is than their model: the same every time for one `id`.
static func size_of(id: String, model_id: String) -> float:
	var model: String = model_of(id, model_id)
	return 1.0 + (float(_number(_who(id) + "size") % 201) / 100.0 - 1.0) * (SIZES["kid"] if model in KIDS else SIZES["grown"])


## The colours `id` wears ({part: Color}, PeoplePaint.dress), their main piece in `tint` (white: the model's own).
static func colours_of(id: String, model_id: String, tint: Color) -> Dictionary:
	var model: String = model_of(id, model_id)
	var look: Array = _look(id)
	if look.is_empty():
		var n: int = _number(id)
		look = [model, SKINS.keys()[n / 7 % SKINS.size()], HAIRS.keys()[n / 53 % 5], "", {}]
	var out: Dictionary = {"skin": SKINS[look[1]], "hair": HAIRS[look[2]]}
	if str(look[3]) != "":
		out["bottom"] = Color(str(look[3]))
	for part: String in look[4]:
		out[part] = look[4][part] if part == PeoplePaint.WEARS else Color(str(look[4][part]))
	if not tint.is_equal_approx(Color.WHITE):
		out[MAIN.get(model, "top")] = Color(tint, 1.0)
		if WITH_MAIN.has(model):
			out[WITH_MAIN[model][0]] = Color(tint, 1.0).darkened(WITH_MAIN[model][1])
	return out


## The model of the gym leader `id` (Hazel's for one who has none), or of the healer.
static func leader_path(id: String) -> String:
	return path_of(id if id in LEADERS or id == HEALER else LEADERS[0])


## Where a place's hat sits on `id`'s own head: [its place, its size], from the place `at` it was given (on top
## of the head when Vector3.INF) on a body `grow` times its size.
static func hat_on(id: String, model_id: String, at: Vector3, grow: float) -> Array:
	var own: Vector2 = HEADS.get(model_of(id, model_id), Vector2(HAT_FROM.get(model_id, HAT_HEAD), 1.0)) * size_of(id, model_id)
	var over := Vector3(0.0, HAT_TOP, 0.0)
	if at != Vector3.INF:
		over = at / grow - Vector3(0.0, HAT_FROM.get(model_id, HAT_HEAD), 0.0)
		if absf(over.y) < HAT_NEAR:
			over.y = 0.0
	return [(Vector3(0.0, own.x, 0.0) + over * own.y) * grow, own.y * grow]


## The look written down for `id` (LOOKS, or a passer-by's in TownFolk), [] when there is none.
static func _look(id: String) -> Array:
	return LOOKS.get(_who(id), TownFolk.look(id))


## The person `id` is, whichever of their ids it is ("juno_3" is juno): one face for all of them (TalkFace).
static func who_is(id: String) -> String:
	return _who(id)


## "juno_3" and "juno_msg" are Juno again: a story's later meetings keep the look of the first.
static func _who(id: String) -> String:
	if LOOKS.has(id) or not id.contains("_") or id.begins_with(TownFolk.ID):
		return id
	return id.substr(0, id.rfind("_"))


static func _number(id: String) -> int:
	return absi(hash(_who(id)))
