class_name GameGyms
extends RefCounted
## The five gyms, as data: a gym fight is started with one of these (Battle.start(..., gym)), so the
## leader's team, the badge it gives and its prize come from here, not from the fight's code.
## Badge ids are what the save's "badges" list holds; "first" is the Sprout Badge older saves have.
## Teams are [species, level], tuned to the chapters' wild levels (PlaceMaps) and trainers
## (data/story/): a little above what the player meets on the way. Sol keeps Diamondknite and
## Obsidraan out of his team: one joins the player at the ending, the other is met after it.
## "model" is the badge's 3D model (ItemModel id) the badge screen shows (BadgeCard); a gym without
## one shows the screen without the picture until its badge is made.
## After the ending (the story's StoryLife.GAME_COMPLETE) a leader whose badge the player has fights a
## rematch: the same titans, each REMATCH_BOOST levels up and at least REMATCH_FLOOR.
## Before the leader come the gym's two members (MEMBERS), who must be beaten
## in order: next_member() says whose turn it is. A member is a story trainer (StoryBook adds them, with
## the flag "beat_<id>" once beaten) who stands in the gym (GymLife); they are never needed again once
## the badge is won, so a save from before there were members keeps its badge and its rematches.

const FIRST: String = "first"
const REMATCH_BOOST: int = 10
const REMATCH_FLOOR: int = 30

## In story order.
const ORDER: Array[String] = ["first", "tide", "ember", "gale", "star"]

const GYMS: Dictionary[String, Dictionary] = {
	"first": {"badge": "first", "badge_name": "Sprout Badge", "leader": "Hazel", "type": "nature", "prize": 100, "model": "badge-1",
			"team": [["boulderback", 4], ["thornbeast", 4], ["blazehound", 5]]},
	"tide": {"badge": "tide", "badge_name": "Tide Badge", "leader": "Marlo", "type": "water", "prize": 150,
			"team": [["frostfang", 9], ["splashfin", 10], ["gnashor", 11]]},
	"ember": {"badge": "ember", "badge_name": "Ember Badge", "leader": "Bram", "type": "fire", "prize": 200,
			"team": [["magmaw", 13], ["blazehound", 14], ["emberclaw", 15], ["coalcub", 13]]},
	"gale": {"badge": "gale", "badge_name": "Gale Badge", "leader": "Wren", "type": "storm", "prize": 250,
			"team": [["galeforce", 18], ["voltjaw", 19], ["skarn", 20], ["stormzilla", 21]]},
	"star": {"badge": "star", "badge_name": "Star Badge", "leader": "Sol", "type": "cosmic", "prize": 300,
			"team": [["diamondhead", 23], ["cristallord", 24], ["skarn", 24], ["drageen", 26]]},
}

## Where a member stands ("where" in the story's data): in their gym's room, before their gate.
const IN_GYM: String = "gym"

## Each gym's two members, in the order they are fought: a story trainer's data (data/story/README.md)
## with its "id". Their titans are the gym's type, a little under its leader's; their looks are the
## story's models in clothes of their own (GymOutfit): "tint" the top's colour, "bottom" the shorts' or
## skirt's and the cap's.
const MEMBERS: Dictionary[String, Array] = {
	"first": [
		{"id": "gym_fern", "name": "Fern", "model": "tamer", "tint": "#2f8a4c", "bottom": "#f2c53d", "team": [["vinelet", 3]], "prize": 20,
				"before": ["Hi, I'm Fern! My titan loves sunny days.", "Let's have a friendly fight!"],
				"won": ["Wow, well played!", "Moss is next. Go on through!"],
				"lost": ["Good try! Take a rest, then come back.", "I'll be waiting in the gym."],
				"chat": ["You were great! I'm cheering for you."]},
		{"id": "gym_moss", "name": "Moss", "model": "healer", "tint": "#56763a", "bottom": "#7d4a2a", "team": [["mossling", 3], ["pebblump", 4]], "prize": 25,
				"before": ["I'm Moss. My titans are calm and strong.", "Beat us, and you can meet Hazel!"],
				"won": ["You two make a lovely team!", "Titans tired? Heal them first. I'll keep the gate open."],
				"lost": ["So close! Have a rest and try again.", "Fern's gate stays open for you."],
				"chat": ["Hazel is waiting for you. You can do it!"]},
	],
	"tide": [
		{"id": "gym_finn", "name": "Finn", "model": "tamer", "tint": "#1f78c0", "bottom": "#f4efe2", "team": [["bubbo", 8], ["driplet", 8]], "prize": 40,
				"before": ["Hey, I'm Finn! Mind the puddles.", "My titans love to splash. Ready?"],
				"won": ["Splash! You got us!", "Pearl is next. Swim on through!"],
				"lost": ["Nice swim! Take a rest, then come back.", "I'll be waiting in the gym."],
				"chat": ["Go, go, go! I'm cheering for you."]},
		{"id": "gym_pearl", "name": "Pearl", "model": "healer", "tint": "#eef3fa", "bottom": "#2f62a8", "team": [["frostnip", 8], ["splashfin", 9]], "prize": 50,
				"before": ["I'm Pearl. Cool water, cool head!", "Beat us, and you can meet Marlo!"],
				"won": ["What a wave! You were wonderful.", "Titans tired? Heal them first. I'll keep the gate open."],
				"lost": ["So close! Have a rest and try again.", "Finn's gate stays open for you."],
				"chat": ["Marlo is waiting for you. Make a splash!"]},
	],
	"ember": [
		{"id": "gym_rusty", "name": "Rusty", "model": "tamer", "tint": "#b23a28", "bottom": "#3f3338", "team": [["coalcub", 12], ["magmite", 12]], "prize": 60,
				"before": ["I'm Rusty! I keep the campfire going.", "My titans are warmed up. Are yours?"],
				"won": ["Ha! You're on fire!", "Saffron is next. Go on through!"],
				"lost": ["Good try! Take a rest, then come back.", "I'll keep the fire warm for you."],
				"chat": ["You've got spark! I'm cheering for you."]},
		{"id": "gym_saffron", "name": "Saffron", "model": "healer", "tint": "#f2b22e", "bottom": "#a63c24", "team": [["cinderpup", 12], ["magmaw", 13]], "prize": 70,
				"before": ["I'm Saffron. Toasty in here, isn't it?", "Beat us, and you can meet Bram!"],
				"won": ["That was a warm, bright fight!", "Titans tired? Heal them first. I'll keep the gate open."],
				"lost": ["So close! Have a rest and try again.", "Rusty's gate stays open for you."],
				"chat": ["Bram is waiting for you. Shine bright!"]},
	],
	"gale": [
		{"id": "gym_windy", "name": "Windy", "model": "healer", "tint": "#cfe6f2", "bottom": "#5a5fb8", "team": [["gustling", 16], ["zaplet", 17]], "prize": 80,
				"before": ["Whoosh! I'm Windy. Hold on to your hat!", "My titans ride the breeze. Ready?"],
				"won": ["You blew us away!", "Bolt is next. Go on through!"],
				"lost": ["Good try! Take a rest, then come back.", "I'll be waiting in the gym."],
				"chat": ["The wind is on your side today!"]},
		{"id": "gym_bolt", "name": "Bolt", "model": "tamer", "tint": "#46459a", "bottom": "#f4cf36", "team": [["sparkit", 17], ["galeforce", 17]], "prize": 90,
				"before": ["I'm Bolt! Quick, quick, quick!", "Beat us, and you can meet Wren!"],
				"won": ["Zing! You were faster than me!", "Titans tired? Heal them first. I'll keep the gate open."],
				"lost": ["So close! Have a rest and try again.", "Windy's gate stays open for you."],
				"chat": ["Wren is waiting for you. Be quick!"]},
	],
	"star": [
		{"id": "gym_stella", "name": "Stella", "model": "tamer", "tint": "#5a45a8", "bottom": "#f3cf5e", "team": [["diamondhead", 22], ["cristallord", 22]], "prize": 100,
				"before": ["Hello! I'm Stella. I count the stars.", "My titans sparkle. Want to see?"],
				"won": ["You shine so bright!", "Leo is next. Go on through!"],
				"lost": ["Good try! Take a rest, then come back.", "The stars and I will wait."],
				"chat": ["I named a star after your team!"]},
		{"id": "gym_leo", "name": "Leo", "model": "healer", "tint": "#8f66d6", "bottom": "#2e2c66", "team": [["drageen", 23], ["cristallord", 23]], "prize": 110,
				"before": ["I'm Leo. This is the last gate of all.", "Beat us, and you can meet Sol!"],
				"won": ["What a team! Sol will love this fight.", "Titans tired? Heal them first. I'll keep the gate open."],
				"lost": ["So close! Have a rest and try again.", "Stella's gate stays open for you."],
				"chat": ["Sol is waiting for you. Reach for the stars!"]},
	],
}


## One gym's data ({} with a warning for an id that is not a gym).
static func of(id: String) -> Dictionary:
	if not GYMS.has(id):
		push_warning("GameGyms: no gym '%s'" % id)
		return {}
	return GYMS[id]


## The gym leader's titans, made fresh for a fight. A species the titan data does not have is a
## mistake in this file: it is left out with an error (which fails tests/check.sh).
## `rematch`: at the rematch levels (rematch_level).
static func team_of(id: String, titans: GameTitans, rematch: bool = false) -> Array[Fighter]:
	var out: Array[Fighter] = []
	for entry: Variant in of(id).get("team", []):
		var level: int = rematch_level(int(entry[1])) if rematch else int(entry[1])
		var f: Fighter = Fighter.make(titans, str(entry[0]), level)
		if f != null:
			out.append(f)
		else:
			push_error("GameGyms: gym '%s' has a titan the data does not know: %s" % [id, entry[0]])
	return out


## A gym titan's level in a rematch.
static func rematch_level(level: int) -> int:
	return maxi(level + REMATCH_BOOST, REMATCH_FLOOR)


## True when gym `id` fights a rematch for this player: after the ending, with its badge won.
static func is_rematch(id: String, badges: Array[String], flags: Array[String]) -> bool:
	return flags.has(StoryLife.GAME_COMPLETE) and badges.has(str(of(id).get("badge", id)))


## Gym `id`'s members, in the order they are fought.
static func members_of(id: String) -> Array:
	return MEMBERS.get(id, [])


## The flag that says member `member_id` is beaten (the story's trainers', BattleLife sets it).
static func beaten_flag(member_id: String) -> String:
	return "beat_" + member_id


## How many of gym `id`'s members the player is past: those beaten, in order; all of them with the
## badge won (a save from before there were members).
static func members_passed(id: String, badges: Array[String], flags: Array[String]) -> int:
	var members: Array = members_of(id)
	if badges.has(str(of(id).get("badge", id))):
		return members.size()
	for i: int in members.size():
		if not flags.has(beaten_flag(str(members[i]["id"]))):
			return i
	return members.size()


## The member the player must beat next in gym `id` ("" when the leader is next).
static func next_member(id: String, badges: Array[String], flags: Array[String]) -> String:
	var passed: int = members_passed(id, badges, flags)
	return str(members_of(id)[passed]["id"]) if passed < members_of(id).size() else ""
