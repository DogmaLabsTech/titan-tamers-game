class_name PeopleLooks
extends RefCounted
## Who looks like what: every person of the story (data/story/, GameGyms.MEMBERS) gets one of the people models
## (scripts/story/blender/build_people.py) with a skin, hair and clothes of their own, painted by PeoplePaint.
## The person's colour in the data ("tint") is their main piece of clothing. Someone who is not in LOOKS gets a
## look by their name, always the same one: a kid for the data's model "tamer", a grown-up for "healer".

const DIR: String = "res://assets/story/people/"
const KIDS: Array[String] = ["boy", "tinkerer", "girl", "explorer"]
const GROWN_UPS: Array[String] = ["man", "woman"]
## The part that takes the person's colour, where it is not the top: a waistcoat, a pinafore dress.
const MAIN: Dictionary[String, String] = {"man": "extra", "girl": "bottom"}
## The middle of each model's head (m) and its size beside the tamer's (build_people.py, BUILDS), for hats.
const HEADS: Dictionary[String, Vector2] = {
	"boy": Vector2(1.45, 1.0), "explorer": Vector2(1.45, 1.0), "tinkerer": Vector2(1.399, 0.965), "girl": Vector2(1.399, 0.965),
	"man": Vector2(1.55, 0.965), "woman": Vector2(1.55, 0.965), "grandpa": Vector2(1.511, 0.941), "grandma": Vector2(1.457, 0.907),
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
	"rowan": ["grandpa", "peach", "white", "", {}],
	"bramble": ["boy", "honey", "dark", "8a6a44", {}],
	"tinker": ["tinkerer", "brown", "black", "a86a34", {}],
	"wisp": ["girl", "fair", "straw", "", {}],
	"professor": ["man", "tan", "dark", "3b3f55", {"trim": "e8c25a"}],
	"class_a": ["boy", "deep", "black", "5a4a6e", {}],
	"class_b": ["girl", "peach", "straw", "", {}],
	"class_c": ["tinkerer", "honey", "ginger", "4a5a5e", {}],
	"class_d": ["explorer", "tan", "black", "3e3a70", {"extra": "f2d06a"}],
	"thistle": ["grandma", "fair", "silver", "", {}],
	"juno": ["explorer", "tan", "black", "3f5478", {"extra": "3f8f8a"}],
	"puddle": ["tinkerer", "fair", "ginger", "8a5638", {"shoes": "d9a23c"}],
	"clover": ["girl", "peach", "chestnut", "", {}],
	"gravel": ["boy", "deep", "black", "5a4a3c", {}],
	"pim": ["man", "honey", "dark", "f0ead8", {"trim": "e8c25a"}],
	"shelly": ["girl", "tan", "black", "", {}],
	"nets": ["grandpa", "brown", "silver", "4a5a5e", {}],
	"kip": ["boy", "honey", "ginger", "3f6f8f", {}],
	"coral": ["explorer", "deep", "black", "f0e2c4", {"extra": "3fa09a"}],
	"reed": ["tinkerer", "honey", "chestnut", "5f7a4a", {}],
	"sizzle": ["woman", "tan", "black", "7a3a30", {}],
	"cole": ["tinkerer", "fair", "dark", "8a5c3c", {}],
	"pip": ["boy", "brown", "black", "5a4a6e", {}],
	"toasty": ["grandma", "peach", "white", "8a4a40", {"extra": "f0d8a8"}],
	"flint": ["boy", "tan", "dark", "4e4640", {}],
	"ashley": ["explorer", "fair", "ginger", "6b5138", {"extra": "7c9a4a"}],
	"dot": ["woman", "fair", "straw", "8a6a3e", {}],
	"breeze": ["girl", "deep", "black", "", {}],
	"tuck": ["tinkerer", "tan", "black", "4a6f9a", {}],
	"kite": ["explorer", "peach", "chestnut", "6a5a9a", {"extra": "f2d06a"}],
	"skye": ["explorer", "honey", "dark", "f0ead8", {"extra": "f08a6a"}],
	"gusty": ["boy", "fair", "ginger", "4e5a84", {}],
	"lumi": ["woman", "brown", "black", "3e3a70", {"extra": "f4e8c0"}],
	"comet": ["tinkerer", "deep", "black", "4a4a86", {}],
	"nova": ["girl", "honey", "dark", "", {}],
	"orbit": ["grandpa", "honey", "silver", "3e4260", {}],
	"astra": ["explorer", "brown", "black", "3e3a70", {"extra": "f2d06a"}],
	"vega": ["boy", "tan", "black", "3f4a6e", {}],
	"wick": ["grandpa", "brown", "white", "3e4a6e", {}],
	"tansy": ["girl", "honey", "black", "", {}],
	"gym_fern": ["girl", "honey", "chestnut", "", {}],
	"gym_moss": ["man", "tan", "dark", "", {}],
	"gym_finn": ["boy", "peach", "straw", "", {}],
	"gym_pearl": ["woman", "fair", "black", "", {}],
	"gym_rusty": ["tinkerer", "peach", "ginger", "", {}],
	"gym_saffron": ["woman", "brown", "black", "", {}],
	"gym_windy": ["woman", "honey", "straw", "", {}],
	"gym_bolt": ["boy", "deep", "black", "", {}],
	"gym_stella": ["explorer", "tan", "black", "", {"extra": "f3cf5e"}],
	"gym_leo": ["man", "fair", "chestnut", "", {}],
}
## The other gyms' leaders share Hazel's model: a skin and hair of their own beside their colours (GymOutfit).
const LEADERS: Dictionary[String, Array] = {"marlo": ["tan", "black"], "bram": ["honey", "ginger"], "wren": ["fair", "straw"], "sol": ["deep", "black"]}


## The model `id` has ("boy", "grandma", ...); model_id is the data's ("tamer" or "healer").
static func model_of(id: String, model_id: String) -> String:
	var known: Array = LOOKS.get(_who(id), [])
	if not known.is_empty():
		return known[0]
	var among: Array[String] = GROWN_UPS if model_id == "healer" else KIDS
	return among[_number(id) % among.size()]


static func path_of(model: String) -> String:
	return DIR + model + ".glb"


## The colours `id` wears ({part: Color}, PeoplePaint.dress), their main piece in `tint` (white: the model's own).
static func colours_of(id: String, model_id: String, tint: Color) -> Dictionary:
	var model: String = model_of(id, model_id)
	var look: Array = LOOKS.get(_who(id), [])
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
	return out


## The skin and hair of the gym leader `id`, beside their gym's colours ({} for Hazel).
static func leader_colours(id: String) -> Dictionary:
	if not LEADERS.has(id):
		return {}
	return {"skin": SKINS[LEADERS[id][0]], "hair": HAIRS[LEADERS[id][1]]}


## Where a place's hat sits on `id`'s own head: [its place, its size], from the place `at` it was given (on top
## of the head when Vector3.INF) on a body `grow` times its size.
static func hat_on(id: String, model_id: String, at: Vector3, grow: float) -> Array:
	var own: Vector2 = HEADS.get(model_of(id, model_id), Vector2(HAT_FROM.get(model_id, HAT_HEAD), 1.0))
	var over := Vector3(0.0, HAT_TOP, 0.0)
	if at != Vector3.INF:
		over = at / grow - Vector3(0.0, HAT_FROM.get(model_id, HAT_HEAD), 0.0)
		if absf(over.y) < HAT_NEAR:
			over.y = 0.0
	return [(Vector3(0.0, own.x, 0.0) + over * own.y) * grow, own.y * grow]


## "juno_3" and "juno_msg" are Juno again: a story's later meetings keep the look of the first.
static func _who(id: String) -> String:
	if LOOKS.has(id) or not id.contains("_"):
		return id
	return id.substr(0, id.rfind("_"))


static func _number(id: String) -> int:
	return absi(hash(_who(id)))
