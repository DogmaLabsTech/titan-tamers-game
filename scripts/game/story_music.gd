class_name StoryMusic
extends Node
## Story Mode's music, added by StoryScreen (StoryMusic.attach, one call): the town's tune in the
## town and in its buildings, the wild tune past the gate, in every place (PlaceTravel: past the
## opening in another place's north hedge, GamePlaces.in_wild). A fight plays its own (FightSound);
## once it is over the place's tune comes back. A new place adds its tune to PLACE_MUSIC and says
## where it is in place_now(). While a story event asks for music of its own (StoryLife.music_now:
## the villains' tune, the ending's), that plays instead. A place may choose its own tunes (piece_now).

## The piece (GameAudio.LOOPS) for each kind of place.
const PLACE_MUSIC: Dictionary[String, String] = {"town": "town", "room": "town", "wild": "wild"}
## Each place's own tunes, by kind of place (a place's "music" key naming other pieces comes first;
## one naming only PLACE_MUSIC's defaults does not hide these). Starfall Summit chooses its own.
const PLACE_TUNES: Dictionary[String, Dictionary] = {
	"shellport": {"town": "river", "wild": "river_wild", "room": "river_room"},
	"cinder-hollow": {"town": "forge", "wild": "forge_wild", "room": "forge_room"},
	"galecrest": {"town": "thunder", "wild": "thunder_wild", "room": "thunder_room"},
}
## Metres past the hedge line before the tune changes, so standing on the line never flips it.
const EDGE: float = 0.75

var screen: StoryScreen
var tamer: Tamer
var doors: BuildingDoors
var fights: BattleLife
var travel: PlaceTravel
var audio: GameAudio
var _outdoors: String = "town"
var _heard: String = ""


static func attach(story: StoryScreen) -> StoryMusic:
	var music := StoryMusic.new()
	music.name = "StoryMusic"
	music.screen = story
	story.add_child(music)
	return music


func _ready() -> void:
	tamer = screen.tamer()
	doors = screen.get_node("Doors") as BuildingDoors
	fights = screen.get_node_or_null("BattleLife") as BattleLife
	travel = screen.get_node_or_null("PlaceTravel") as PlaceTravel
	audio = GameAudio.of(self)
	_listen()  # The title tune may still be playing.


## "room" inside a building, "wild" past the town's north hedge (in any place), else "town" (EDGE
## metres past the line before it changes).
func place_now() -> String:
	if doors.trip != BuildingDoors.Trip.OUTSIDE:
		return "room"
	var area: String = travel.area if travel != null else GamePlaces.HEARTHFIELD
	var at: Vector3 = tamer.global_position
	if GamePlaces.in_wild(area, at + Vector3(0.0, 0.0, EDGE)):
		_outdoors = "wild"
	elif not GamePlaces.in_wild(area, at - Vector3(0.0, 0.0, EDGE)):
		_outdoors = "town"
	return _outdoors


func _process(_delta: float) -> void:
	if fights != null and fights.fight != null:
		_listen()
		return
	var story: StoryLife = screen.get_node_or_null("StoryLife") as StoryLife
	if story != null and story.quiet:
		audio.music("")
	elif story != null and not story.music_now.is_empty():
		audio.music(story.music_now)
	else:
		audio.music(piece_now())
	_listen()


## The tune has to start. A fight can have its piece waiting for the first clash.
func _listen() -> void:
	if fights == null or audio.waiting or audio.current.is_empty() or audio.current == _heard:
		return
	_heard = audio.current
	fights.party.handbook["tune:" + _heard] = true


## The piece for where the tamer is (place_now()): piece_for() in the place the tamer is in.
func piece_now() -> String:
	return piece_for(travel.area if travel != null else GamePlaces.HEARTHFIELD, place_now())


## The piece for kind of place `kind` (town, wild, room) in place `area`: the place's own "music" key
## (the world kit's: {town, wild, room}, pieces of GameAudio.LOOPS; docs/world-kit.md) when it names
## another piece than PLACE_MUSIC's, else PLACE_TUNES' for the place, else PLACE_MUSIC's.
static func piece_for(area: String, kind: String) -> String:
	var own: Dictionary = PlaceMaps.of(area).get("music", {}) if PlaceMaps.has(area) else {}
	var piece: String = str(own.get(kind, PLACE_MUSIC[kind]))
	if piece == PLACE_MUSIC[kind]:
		piece = str(PLACE_TUNES.get(area, {}).get(kind, piece))
	return piece if GameAudio.LOOPS.has(piece) else PLACE_MUSIC[kind]
