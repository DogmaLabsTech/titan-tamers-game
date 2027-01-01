class_name TamerHandbook
extends RefCounted
## What this tamer can look up. The story sets the tip flags and the Titan-dex keeps
## every kind once owned. Only the other side of a fight and the tunes need remembering.

## A piece shared by several places has one button. The title tune plays on the summit too.
const PIECES: Dictionary[String, String] = {
	"title": "Main menu", "fight": "Wild battle", "gym": "Gym battle", "villain": "Villains", "ending": "Ending",
}


static func tips(party: Party) -> Dictionary[String, String]:
	var read: Dictionary[String, String] = {}
	for tip: Dictionary in StoryBook.shared().tips:
		var flag: String = StoryBook.tip_flag(tip)
		if party.has_flag(flag):
			read[flag] = HeroName.fill(StoryBook.tip_words(tip), party.save)
	return read


## A badge tells us the whole team was met, even on an old save.
static func types(party: Party) -> Array[String]:
	var kinds: Dictionary[String, bool] = party.kinds_had.duplicate()
	for fighter: Fighter in party.fighters:
		kinds[fighter.id] = true
	for gym: String in GameGyms.ORDER:
		if party.badges.has(gym):
			for pair: Array in GameGyms.of(gym)["team"]:
				kinds[pair[0]] = true
	var met: Dictionary[String, bool] = {}
	for id: String in kinds:
		var titan: GameTitans.Titan = party.titans.get_titan(id)
		if titan != null:
			met[titan.type] = true
	var found: Array[String] = []
	for type: String in GameTheme.TYPE_COLORS:
		if met.has(type) or party.handbook.has("type:" + type):
			found.append(type)
	return found


## Use the same choice of music and the same names as the map. An open road alone
## says nothing about which places the tamer has been to.
static func tunes(party: Party) -> Dictionary[String, String]:
	var names: Dictionary[String, String] = PIECES.duplicate()
	for area: String in GamePlaces.ORDER:
		var town: String = GamePlaces.title(area)
		var places: Dictionary = {"town": town, "wild": GamePlaces.wild_name(area), "room": town + " indoors"}
		for kind: String in places:
			var piece: String = StoryMusic.piece_for(area, kind)
			if not names.has(piece):
				names[piece] = places[kind]
	var heard: Dictionary[String, String] = {}
	for piece: String in names:
		if party.handbook.has("tune:" + piece):
			heard[piece] = names[piece]
	if party.badges.any(GameGyms.ORDER.has):
		heard["gym"] = names["gym"]
	if party.has_flag(StoryLife.GAME_COMPLETE):
		heard["ending"] = names["ending"]
	return heard
