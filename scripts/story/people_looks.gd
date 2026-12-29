class_name PeopleLooks
extends RefCounted
## Who looks like what: every person of the story (data/story/, GameGyms.MEMBERS) gets one of the townsfolk's models
## (scripts/story/blender/build_folk.py) with a skin, hair and clothes of their own, painted by PeoplePaint. The opening
## film's people have models of their own (scripts/story/blender/build_people.py).
## The person's colour in the data ("tint") is their main piece of clothing. Someone who is not in LOOKS gets a
## look by their name, always the same one: a kid for the data's model "tamer", a grown-up for "healer".

const DIR: String = "res://assets/story/folk/"
const OLDER_DIR: String = "res://assets/story/people/"
## The film's models (a look names them with this before their name), only for the opening film.
const OLDER: String = "older:"
const KIDS: Array[String] = ["boy", "bob_girl", "curls_boy", "braids_girl", "crop_boy", "waves_girl", "curtains_boy", "girl", "cap_boy", "puffs_girl"]
const GROWN_UPS: Array[String] = ["beard_man", "bun_lady", "neat_man", "short_lady", "wave_lady"]
## The part that takes the person's colour, where it is not the top: dungarees, a pinafore, a cap and its sleeves.
const MAIN: Dictionary[String, String] = {
	"older:man": "extra", "older:girl": "bottom", "bob_girl": "bottom", "puffs_girl": "bottom", "cap_boy": "extra", "knit_grandpa": "bottom",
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
	"girl": Vector2(1.447, 1.075), "bob_girl": Vector2(1.439, 1.129),
	"puffs_girl": Vector2(1.447, 1.086), "waves_girl": Vector2(1.455, 1.075),
	"braids_girl": Vector2(1.441, 1.145), "boy": Vector2(1.447, 1.075),
	"curls_boy": Vector2(1.446, 1.075), "crop_boy": Vector2(1.453, 1.075),
	"curtains_boy": Vector2(1.455, 1.075), "cap_boy": Vector2(1.442, 1.129),
	"bun_lady": Vector2(1.603, 1.014), "short_lady": Vector2(1.606, 1.004),
	"wave_lady": Vector2(1.602, 1.009), "beard_man": Vector2(1.647, 1.100),
	"neat_man": Vector2(1.651, 1.042), "snow_grandpa": Vector2(1.533, 1.049),
	"knit_grandpa": Vector2(1.560, 1.019), "bun_granny": Vector2(1.456, 1.024),
	"curl_granny": Vector2(1.471, 1.049),
	"older:boy": Vector2(1.45, 1.0), "older:explorer": Vector2(1.45, 1.0), "older:tinkerer": Vector2(1.399, 0.965), "older:girl": Vector2(1.399, 0.965), "older:man": Vector2(1.55, 0.965),
}
## The places' hats were made round the tamer's head: its middle (m); at the default place their origin lies
## HAT_TOP over it. A place given with a hat counts from the middle of the data's model's head (HAT_FROM).
const HAT_HEAD: float = 1.45
const HAT_TOP: float = 0.15
const HAT_FROM: Dictionary[String, float] = {"tamer": 1.45, "healer": 1.566, "leader": 1.566}
## A hat placed nearer than this (m) to the head's middle is a hat round the head: it sits right on it.
const HAT_NEAR: float = 0.1

const SKINS: Dictionary[String, Color] = {
	"fair": Color("f4c6a6"), "peach": Color("e9ae86"), "honey": Color("d99a6c"), "tan": Color("c4875a"), "brown": Color("a06a44"), "deep": Color("7c4e33"),
}
const HAIRS: Dictionary[String, Color] = {
	"black": Color("2a1f1f"), "dark": Color("4a2d1e"), "chestnut": Color("7a4526"), "ginger": Color("bf6a30"), "straw": Color("d8a54e"), "white": Color("ece6da"), "silver": Color("d2d0d2"),
}
## Person id: [model, skin, hair, the bottom's colour ("" the model's own), {other parts: colour}].
const LOOKS: Dictionary[String, Array] = {
	"rowan": ["snow_grandpa", "peach", "white", "5a5f6a", {}],
	"bramble": ["boy", "honey", "dark", "8a6a44", {"shoes": "c9702e", "socks": "c9b48c"}],
	"tinker": ["curtains_boy", "brown", "black", "a86a34", {"shoes": "e8e0d0", "extra": "2f2a30"}],
	"wisp": ["waves_girl", "fair", "straw", "", {"extra": "f0c05a", "shoes": "5a3d2e"}],
	"professor": ["older:man", "tan", "dark", "3b3f55", {"trim": "e8c25a"}],
	"class_a": ["older:boy", "deep", "black", "5a4a6e", {}],
	"class_b": ["older:girl", "peach", "straw", "", {}],
	"class_c": ["older:tinkerer", "honey", "ginger", "4a5a5e", {}],
	"class_d": ["older:explorer", "tan", "black", "3e3a70", {"extra": "f2d06a"}],
	"thistle": ["bun_granny", "fair", "silver", "5a5674", {}],
	"juno": ["girl", "peach", "ginger", "3f5478", {"extra": "3f8f8a", "shoes": "3f8f8a", "socks": "2f3450"}],
	"puddle": ["cap_boy", "fair", "ginger", "8a5638", {"shoes": "d9a23c"}],
	"clover": ["braids_girl", "peach", "chestnut", "7a5638", {"extra": "f0b63c", "shoes": "6a4a34", "socks": "f0e2c4"}],
	"gravel": ["crop_boy", "deep", "black", "5a4a3c", {"under": "7a8a5a", "extra": "f3ead6"}],
	"pim": ["neat_man", "honey", "dark", "f0ead8", {"under": "fbf6ea", "shoes": "4a3a34"}],
	"shelly": ["bob_girl", "tan", "black", "", {"top": "fbf6ea", "trim": "fbf6ea", "shoes": "3fa09a"}],
	"nets": ["snow_grandpa", "brown", "silver", "4a5a5e", {"under": "e8e0c8"}],
	"kip": ["boy", "honey", "ginger", "3f6f8f", {"shoes": "f6eedd"}],
	"coral": ["braids_girl", "deep", "black", "3fa09a", {"extra": "f0e2c4", "shoes": "f0e2c4", "socks": "fbf6ea"}],
	"reed": ["cap_boy", "honey", "chestnut", "5f7a4a", {"shoes": "8a5638"}],
	"sizzle": ["bun_lady", "tan", "black", "7a3a30", {"extra": "fbf1dc"}],
	"cole": ["curls_boy", "fair", "dark", "8a5c3c", {"shoes": "5a4a44", "socks": "d8cfc0"}],
	"pip": ["crop_boy", "brown", "black", "5a4a6e", {"under": "e8e0d0", "shoes": "4a3a5a"}],
	"toasty": ["curl_granny", "peach", "white", "8a4a40", {"extra": "f0d8a8"}],
	"flint": ["boy", "tan", "dark", "4e4640", {"shoes": "8a4a34"}],
	"ashley": ["braids_girl", "fair", "ginger", "6b5138", {"extra": "7c9a4a", "shoes": "7a4f32", "socks": "7c9a4a"}],
	"dot": ["bun_lady", "fair", "straw", "8a6a3e", {"extra": "fbf6ea"}],
	"breeze": ["puffs_girl", "deep", "black", "", {"extra": "f0c05a", "socks": "f0c05a", "shoes": "d9574a"}],
	"tuck": ["curtains_boy", "tan", "black", "4a6f9a", {"shoes": "d9574a", "extra": "3a3a44"}],
	"kite": ["braids_girl", "peach", "chestnut", "6a5a9a", {"extra": "f2d06a", "shoes": "6a5a9a", "socks": "f6eedd"}],
	"skye": ["waves_girl", "honey", "dark", "", {"extra": "f08a6a", "shoes": "f0ead8"}],
	"gusty": ["cap_boy", "fair", "ginger", "4e5a84", {"shoes": "e8c25a"}],
	"lumi": ["wave_lady", "brown", "black", "3e3a70", {"shoes": "4a3a5a"}],
	"comet": ["curls_boy", "deep", "black", "4a4a86", {"shoes": "8f6bff", "socks": "fbf6ea"}],
	"nova": ["puffs_girl", "honey", "dark", "", {"extra": "6a5aa8", "socks": "6a5aa8", "shoes": "4a4a86"}],
	"orbit": ["snow_grandpa", "honey", "silver", "3e4260", {"under": "d8d8e8"}],
	"astra": ["braids_girl", "brown", "black", "3e3a70", {"extra": "f2d06a", "shoes": "4a3a5a", "socks": "f2d06a"}],
	"vega": ["curtains_boy", "tan", "black", "3f4a6e", {"shoes": "d9574a"}],
	"wick": ["knit_grandpa", "brown", "white", "", {"top": "e8dcc4", "trim": "e8dcc4", "extra": "3e4a6e", "shoes": "4a3a34"}],
	"tansy": ["bob_girl", "honey", "black", "", {"top": "fbf1dc", "trim": "fbf1dc", "shoes": "f0c05a"}],
	"ebb": ["curl_granny", "brown", "silver", "2f6f86", {"extra": "fbf6ea"}],
	"flo": ["waves_girl", "fair", "ginger", "", {"extra": "3f7f9a", "shoes": "3f7f9a"}],
	"nim": ["beard_man", "deep", "silver", "3f4a6e", {"shoes": "5a4a3c", "socks": "8a93b0"}],
	"dash": ["curls_boy", "peach", "black", "2f3f6e", {"shoes": "f0c05a"}],
	"garnet": ["short_lady", "tan", "ginger", "5a4458", {"shoes": "7a4f32"}],
	"smudge": ["puffs_girl", "honey", "chestnut", "", {"extra": "f0a03c", "socks": "f0a03c", "shoes": "4a3a5a"}],
	"twyla": ["bun_granny", "deep", "silver", "4a3f8a", {"extra": "f0c05a"}],
	"orin": ["girl", "tan", "straw", "3a3f7a", {"extra": "8f6bff", "shoes": "8f6bff"}],
	"gym_fern": ["bob_girl", "honey", "chestnut", "", {}],
	"gym_moss": ["beard_man", "tan", "dark", "", {}],
	"gym_finn": ["curls_boy", "peach", "straw", "", {}],
	"gym_pearl": ["short_lady", "fair", "black", "", {}],
	"gym_rusty": ["cap_boy", "peach", "ginger", "", {"extra": "3f3338"}],
	"gym_saffron": ["wave_lady", "brown", "black", "", {}],
	"gym_windy": ["short_lady", "honey", "straw", "", {}],
	"gym_bolt": ["crop_boy", "deep", "black", "", {}],
	"gym_stella": ["girl", "tan", "black", "", {"extra": "f3cf5e"}],
	"gym_leo": ["neat_man", "fair", "chestnut", "", {}],
}
## The other gyms' leaders share Hazel's model: a skin and hair of their own beside their colours (GymOutfit).
const LEADERS: Dictionary[String, Array] = {"marlo": ["tan", "black"], "bram": ["honey", "ginger"], "wren": ["fair", "straw"], "sol": ["deep", "black"]}


## The model `id` has ("boy", "grandma", ...); model_id is the data's ("tamer" or "healer").
static func model_of(id: String, model_id: String) -> String:
	var known: Array = _look(id)
	if not known.is_empty():
		return known[0]
	var among: Array[String] = GROWN_UPS if model_id == "healer" else KIDS
	return among[_number(id) % among.size()]


static func path_of(model: String) -> String:
	return OLDER_DIR + model.trim_prefix(OLDER) + ".glb" if model.begins_with(OLDER) else DIR + model + ".glb"


## How much bigger or smaller `id` is than their model: the same every time for one `id`.
static func size_of(id: String, model_id: String) -> float:
	var model: String = model_of(id, model_id)
	if model.begins_with(OLDER):
		return 1.0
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
		out[part] = Color(str(look[4][part]))
	if not tint.is_equal_approx(Color.WHITE):
		out[MAIN.get(model, "top")] = Color(tint, 1.0)
		if WITH_MAIN.has(model):
			out[WITH_MAIN[model][0]] = Color(tint, 1.0).darkened(WITH_MAIN[model][1])
	return out


## The skin and hair of the gym leader `id`, beside their gym's colours ({} for Hazel).
static func leader_colours(id: String) -> Dictionary:
	if not LEADERS.has(id):
		return {}
	return {"skin": SKINS[LEADERS[id][0]], "hair": HAIRS[LEADERS[id][1]]}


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


## "juno_3" and "juno_msg" are Juno again: a story's later meetings keep the look of the first.
static func _who(id: String) -> String:
	if LOOKS.has(id) or not id.contains("_") or id.begins_with(TownFolk.ID):
		return id
	return id.substr(0, id.rfind("_"))


static func _number(id: String) -> int:
	return absi(hash(_who(id)))
