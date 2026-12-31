class_name TalkFace
extends RefCounted
## Who is who for the talking box: a speaker's name, as the lines have it, gives the picture, the colour and the crest
## TextBox shows (TalkFace.of). The pictures are taken beforehand from the people's own models (scripts/story/take_faces.gd
## writes assets/story/faces/<id>.webp, a strip: mouth shut, a little open, open, eyes shut), so a talk costs the game
## no more than a picture. Somebody without one yet has the crest of the town in their paint.
## A new person of the story needs nothing here: run take_faces.gd again (test_talk_face.gd says when).

const FOLDER: String = "res://assets/story/faces/%s.webp"
const MESSAGE: String = " (message)"
const TIP: String = "Tip"
const LEADER_ROLE: String = "Gym leader"
## People who are in no chapter file: {id, tint, and a crest that is not their town's}.
const OTHERS: Dictionary[String, Dictionary] = {
	"Healer": {"id": "healer", "tint": "#e0708c", "crest": "heal"}, "Posy": {"id": "posy", "tint": "#ed735c", "crest": "team"}, "Professor Benny": {"id": "professor", "tint": "#2f6f7a"},
}
## A villain's paint: their titans' own is hard to tell from a friend's.
const VILLAIN: Color = Color(0.45, 0.20, 0.62)

## The book the names are looked up in: the story's own while Story Mode is open, else StoryBook.shared().
static var book: StoryBook:
	set(value):
		if value != book:
			book = value
			_ids.clear()
static var _ids: Dictionary[String, String] = {}
static var _strips: Dictionary[String, Texture2D] = {}
static var _coming: Array[String] = []


## What the box shows for `who` ("" nobody).
static func of(who: String) -> TextBox.Look:
	var look := TextBox.Look.new()
	look.who = who
	if who.is_empty():
		return look
	if who == TIP:
		look.colour = TextLook.GOLD
		look.emblem = HudArt.item(GameItems.TAMER_BALL)
		return look
	var id: String = id_of(who)
	var data: Dictionary = _data(who, id)
	var gym: Dictionary = GameGyms.of(GamePlaces.gym_of(str(data.get("area", GamePlaces.HEARTHFIELD))))
	look.crest = str(data.get("crest", gym.get("type", "nature")))
	look.colour = TextLook.paint_of(Color.html(str(data.get("tint", "#ffffff"))), HudArt.paint_of(look.crest))
	if str(data.get("where", "")) == "counter:gym":
		look.leader = true
		look.role = LEADER_ROLE
		look.colour = TextLook.paint_of(HudArt.paint_of(look.crest))
	if str(data.get("model", "")).begins_with(StoryFigure.TITAN):
		look.colour = VILLAIN
		look.titan = true
		look.crest = "cosmic"
	look.emblem = HudArt.icon(look.crest)
	if not id.is_empty():
		look.path = FOLDER % face_id(id)
		look.strip = _strips.get(look.path)
	return look


## The story's id of whoever is called `who` ("" for nobody known).
static func id_of(who: String) -> String:
	if OTHERS.has(who):
		return str(OTHERS[who]["id"])
	if _ids.is_empty():
		var from: StoryBook = _book()
		for some: Dictionary in [from.people, from.trainers]:
			for id: String in some:
				var called: String = str((some[id] as Dictionary).get("name", ""))
				# The first of somebody met more than once; their messages are theirs too.
				if not _ids.has(called):
					_ids[called] = id
	return _ids.get(who, _ids.get(who.trim_suffix(MESSAGE), ""))


static func _book() -> StoryBook:
	return book if book != null else StoryBook.shared()


static func _data(who: String, id: String) -> Dictionary:
	return OTHERS[who] if OTHERS.has(who) else _book().who(id)


## The picture's name: "juno_3" and "juno_msg" are Juno.
static func face_id(id: String) -> String:
	return PeopleLooks.who_is(id)


## Reads these speakers' pictures beside the game, before they are needed.
static func ahead(names: Array[String]) -> void:
	for who: String in names:
		var path: String = of(who).path
		if path.is_empty() or _strips.has(path) or _coming.has(path) or not ResourceLoader.exists(path):
			continue
		if DisplayServer.get_name() == "headless":
			_strips[path] = load(path)  # Godot's stand-in for a screen keeps its pictures in a list only one thread may touch.
		elif ResourceLoader.load_threaded_request(path) == OK:
			_coming.append(path)


## The picture of `look`, once it is there (null: there is none, or it is still on its way).
static func strip(look: TextBox.Look) -> Texture2D:
	if look.path.is_empty():
		return null
	if _coming.has(look.path) and ResourceLoader.load_threaded_get_status(look.path) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		_coming.erase(look.path)
		_strips[look.path] = ResourceLoader.load_threaded_get(look.path) as Texture2D
	return _strips.get(look.path)


## True while the picture of `look` is on its way.
static func coming(look: TextBox.Look) -> bool:
	return _coming.has(look.path)


## Everyone a picture is wanted of: {face id: [story id, data]}.
static func everyone() -> Dictionary[String, Array]:
	var out: Dictionary[String, Array] = {}
	var from: StoryBook = _book()
	for some: Dictionary in [from.people, from.trainers]:
		for id: String in some:
			var data: Dictionary = some[id]
			if not out.has(face_id(id)) and (data.has("model") or str(data.get("where", "")) in ["counter:gym", QuestBook.PASSER_BY]):
				out[face_id(id)] = [id, data]
	for who: String in OTHERS:
		var other: Dictionary = OTHERS[who]
		out[str(other["id"])] = [str(other["id"]), {"model": "healer", "tint": other["tint"], "name": who}]
	return out
