class_name DrawingRules
extends RefCounted
## What a drawing is: the choices on the Upload form, how typed words are cleaned, and the `form` part
## of the request to the home server. The field names, the body and size ids, the labels and the
## 12-letter cap are what the server expects: change them only together with it.

## Longest name or move kept (letters).
const TEXT_MAX: int = 12
const MOVES_MAX: int = 3
## A stored id longer than this is not ours.
const ID_MAX: int = 64
const TYPE_MAX: int = 24

## The element types, in the order the form shows them, with their labels.
const TYPES: Dictionary[String, String] = {
	"fire": "Fire",
	"water": "Water",
	"nature": "Nature",
	"storm": "Storm",
	"cosmic": "Cosmic",
}
## How it moves: the body plans and their words on the form.
const BODIES: Dictionary[String, String] = {
	"quadruped": "Walks on 4 legs",
	"biped": "Stomps on 2 legs",
	"flyer": "Flies",
	"wisp": "Floats",
	"serpent": "Slithers",
	"blob": "Bounces",
	"shelled": "Has a shell",
	"tentacled": "Has tentacles",
	"kaiju": "Giant kaiju",
}
const SIZES: Dictionary[String, String] = {
	"small": "Small",
	"medium": "Medium",
	"big": "Big",
}
## Made-up names offered by "Pick for me" (each 12 letters or less).
const FRIENDLY_NAMES: PackedStringArray = [
	"Puddle Pup", "Zappy", "Mossy", "Biscuit", "Pebble", "Wobbles", "Sparkfin", "Noodle", "Bumble",
	"Fizzwick", "Snuggle", "Glimmer", "Tumble", "Pip", "Sprocket", "Muddle", "Cloudy", "Twiggle",
	"Boomer", "Sunny", "Drizzle", "Pickle", "Marble", "Ziggy", "Fluffle", "Clover", "Rumble", "Squish",
	"Jellybop", "Nimbus",
]
## Example moves shown greyed in the empty move boxes.
const MOVE_EXAMPLES: PackedStringArray = ["Rock Smash", "Tail Swish", "Big Roar"]


## A typed word cleaned: runs of spaces become one, ends trimmed, cut to TEXT_MAX letters.
## Empty when nothing is left.
static func clean_text(raw: String) -> String:
	var words: PackedStringArray = raw.replace("\t", " ").replace("\n", " ").replace("\r", " ").split(" ", false)
	return " ".join(words).left(TEXT_MAX).strip_edges()


## A friendly name from the list, never `avoid` when another one exists.
static func friendly_name(rng: RandomNumberGenerator, avoid: String = "") -> String:
	var pool: PackedStringArray = []
	for n: String in FRIENDLY_NAMES:
		if n != avoid:
			pool.append(n)
	if pool.is_empty():
		pool = FRIENDLY_NAMES
	return pool[rng.randi_range(0, pool.size() - 1)]


## A clean form from what was typed and picked, or {} when the name is empty or a choice is missing
## or unknown. Empty moves are dropped; at most MOVES_MAX are kept.
static func make_form(name: String, type: String, body: String, size: String, moves: PackedStringArray) -> Dictionary:
	var clean_name: String = clean_text(name)
	if clean_name.is_empty() or not TYPES.has(type) or not BODIES.has(body) or not SIZES.has(size):
		return {}
	var kept: Array[String] = []
	for m: String in moves:
		var clean: String = clean_text(m)
		if not clean.is_empty() and kept.size() < MOVES_MAX:
			kept.append(clean)
	return {"name": clean_name, "type": type, "body": body, "size": size, "moves": kept}


## True when `form` is one make_form could have made (used on records read back from disk).
static func is_form(form: Variant) -> bool:
	if not form is Dictionary:
		return false
	var f: Dictionary = form
	if not (f.get("moves") is Array) or (f["moves"] as Array).size() > MOVES_MAX:
		return false
	for m: Variant in f["moves"]:
		if not _is_short_text(m):
			return false
	return _is_short_text(f.get("name")) and f.get("type") is String and TYPES.has(f["type"]) \
		and f.get("body") is String and BODIES.has(f["body"]) and f.get("size") is String and SIZES.has(f["size"])


static func _is_short_text(v: Variant) -> bool:
	return v is String and not (v as String).is_empty() and (v as String).length() <= TEXT_MAX


## The `form` part of the POST to the home server:
## labels go along so a grown-up reading the server's files sees words, not ids.
static func form_payload(id: String, created_at_ms: int, form: Dictionary) -> Dictionary:
	var moves: Array[String] = []
	for m: Variant in form["moves"]:
		moves.append(str(m))
	return {
		"drawingId": id,
		"createdAt": iso_time(created_at_ms),
		"name": form["name"],
		"type": form["type"],
		"body": form["body"],
		"bodyLabel": BODIES[form["body"]],
		"size": form["size"],
		"sizeLabel": SIZES[form["size"]],
		"moves": moves,
	}


## A time as JavaScript's Date.toISOString() writes it: 2026-11-28T09:05:03.042Z (UTC).
static func iso_time(unix_ms: int) -> String:
	var whole: int = floori(unix_ms / 1000.0)
	var ms: int = unix_ms - whole * 1000
	return "%s.%03dZ" % [Time.get_datetime_string_from_unix_time(whole, false), ms]


## Parsed JSON, or null when `text` is not JSON. (JSON.parse_string logs an error line for bad
## input; a reply from a server that is not ours is ordinary here, not an error.)
static func parse_json(text: String) -> Variant:
	var json := JSON.new()
	return json.data if json.parse(text) == OK else null


## A fresh drawing id: a random version-4 UUID.
static func new_id() -> String:
	var b: PackedByteArray = Crypto.new().generate_random_bytes(16)
	b[6] = (b[6] & 0x0f) | 0x40
	b[8] = (b[8] & 0x3f) | 0x80
	var h: String = b.hex_encode()
	return "%s-%s-%s-%s-%s" % [h.substr(0, 8), h.substr(8, 4), h.substr(12, 4), h.substr(16, 4), h.substr(20, 12)]
