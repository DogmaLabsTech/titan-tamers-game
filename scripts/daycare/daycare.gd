class_name Daycare
extends RefCounted
## The Titan Daycare's book: which of the player's titans are being trained there, how far each has come, and what that costs.
## No nodes here, so the tests can check it directly. Party holds one (`party.daycare`) and writes it with everything else;
## the place itself is DaycareLife, its counter DaycarePanel.
##
## How it works (the numbers are the constants below):
## - A titan learns while the player plays: a little for every metre the tamer walks or rides (walked()), more for every fight
##   won (won_fight()). Never by the clock, so nobody has to wait, and nothing is missed by not playing.
## - It costs COINS_A_LEVEL for each level, paid when the titan is picked up; less than a level is free.
## - Training stops once the titan is as strong as the strongest one the player has with them (limit()): the daycare helps the
##   others catch up, the leader still grows by fighting.
## - Any titan can go home at any time. Without enough coins it goes home with the levels the player can pay for.
## - It is healed while it stays, and if it is ready to evolve it does so at the counter, where the player sees it.
##
## A titan at the daycare can never be lost: it leaves the save's "fighters" and joins FIELD in one and the same write, whole
## (every field, known or not) and as it was: what it learned stands beside it as a number, and only a pick-up turns that into
## levels. In the save: {"titans": [{"fighter": <its "fighters" entry>, "xp": <what it learned>}]}. A save without the field
## has nobody there; a game from before the daycare writes the field back untouched.

const FIELD: String = "daycare"
const BEDS: int = 3
const COINS_A_LEVEL: int = 10
const METRES_AN_XP: float = 10.0
const WIN_XP: int = 20

const FULL: String = "All three beds are taken. Pick one up first."
const LAST_ONE: String = "One titan has to stay with you."
const NOT_HERE: String = "That titan is not here any more."
const STRONGEST: String = "%s is your strongest titan already. Bring one that wants to catch up!"
const NEEDS_FIGHTER: String = "The others in your team are worn out. Visit the Medical Center first."
const NOT_SAVED: String = "This could not be saved, so nothing changed."


## One titan that stays there.
class Guest:
	extends RefCounted
	## As it was when it came (its level, nickname, species): picking it up turns `learned` into levels.
	var fighter: Fighter
	## The XP it learned here.
	var learned: int = 0
	## Fields of its entry this version does not know, kept as they were.
	var extra: Dictionary = {}

	## The whole levels it has gained here.
	func levels() -> int:
		return mini(floori(float(fighter.xp + learned) / BattleRules.XP_PER_LEVEL), BattleRules.MAX_LEVEL - fighter.level)

	func level_now() -> int:
		return fighter.level + levels()

	## How far it is on the way to its next level (0 to 1).
	func share() -> float:
		if level_now() >= BattleRules.MAX_LEVEL:
			return 1.0
		return float((fighter.xp + learned) % BattleRules.XP_PER_LEVEL) / BattleRules.XP_PER_LEVEL

	func cost() -> int:
		return levels() * COINS_A_LEVEL

	## The levels `coins` can pay for.
	func levels_for(coins: int) -> int:
		return mini(levels(), floori(float(maxi(coins, 0)) / COINS_A_LEVEL))

	## A copy of it as it goes home with `count` of its levels: grown, evolved, rested. What is left of a level goes along
	## when all of them do.
	func grown(titans: GameTitans, count: int) -> Fighter:
		var out: Fighter = Fighter.from_dict(titans, fighter.to_dict())
		out.gain_xp(titans, learned if count >= levels() else count * BattleRules.XP_PER_LEVEL)
		out.hurt = 0
		return out

	func to_dict() -> Dictionary:
		var out: Dictionary = extra.duplicate()
		out["fighter"] = fighter.to_dict()
		out["xp"] = learned
		return out


## Who is there, the one who came first in front.
var guests: Array[Guest] = []
## Entries this version cannot use (a titan it does not know), written back unchanged; they need no bed.
var _unreadable: Array = []
## A field of the wrong kind, kept until there is something of this game's to put there (null: none).
var _raw: Variant = null
## uid -> what it had learned when the file was last read or written, to merge another copy's changes.
var _base: Dictionary[String, int] = {}
var _metres: float = 0.0


static func read(party: Party) -> Daycare:
	var book := Daycare.new()
	var raw: Variant = party.save.get_field(FIELD)
	if raw is Dictionary and (raw as Dictionary).get("titans", []) is Array:
		for entry: Variant in (raw as Dictionary).get("titans", []):
			var guest: Guest = _guest_of(party.titans, entry)
			if guest == null:
				book._unreadable.append(entry)
			elif party.index_of(guest.fighter.uid) < 0 and book.guest(guest.fighter.uid) == null:
				book.guests.append(guest)
	elif raw != null:
		push_warning("Daycare: the save's daycare is not one this game knows; it is kept as it is")
		book._raw = raw
	book._remember()
	return book


static func _guest_of(titans: GameTitans, entry: Variant) -> Guest:
	if not entry is Dictionary:
		return null
	var fighter: Fighter = Fighter.from_dict(titans, (entry as Dictionary).get("fighter"))
	if fighter == null:
		return null
	var out := Guest.new()
	out.fighter = fighter
	var learned: Variant = (entry as Dictionary).get("xp", 0)
	out.learned = clampi(int(learned), 0, BattleRules.MAX_LEVEL * BattleRules.XP_PER_LEVEL) if learned is float or learned is int else 0
	out.extra = (entry as Dictionary).duplicate()
	out.extra.erase("fighter")
	out.extra.erase("xp")
	return out


func _remember() -> void:
	_base.clear()
	for one: Guest in guests:
		_base[one.fighter.uid] = one.learned


## The guest with this titan's uid, or null.
func guest(uid: String) -> Guest:
	for one: Guest in guests:
		if one.fighter.uid == uid:
			return one
	return null


func beds_free() -> int:
	return maxi(0, BEDS - guests.size())


## True while someone learned something that is not in the file yet (StoryPlace.keep writes it).
func learned_more() -> bool:
	return guests.any(func(one: Guest) -> bool: return one.learned > _base.get(one.fighter.uid, 0))


# ---- training ----

## The level nobody passes here: the strongest titan the player has with them.
static func limit(party: Party) -> int:
	var most: int = 1
	for f: Fighter in party.fighters:
		most = maxi(most, f.level)
	return mini(most, BattleRules.MAX_LEVEL)


## True when `one` has caught up with the player's strongest titan: it learns no more until that one grows.
static func caught_up(party: Party, one: Guest) -> bool:
	return one.level_now() >= limit(party)


## The tamer went `metres` on foot or on the bike.
func walked(party: Party, metres: float) -> void:
	if guests.is_empty():
		return
	_metres += maxf(metres, 0.0)
	var xp: int = floori(_metres / METRES_AN_XP)
	if xp > 0:
		_metres -= xp * METRES_AN_XP
		_teach(party, xp)


## The player won a fight, or caught a titan.
func won_fight(party: Party) -> void:
	_teach(party, WIN_XP)


func _teach(party: Party, xp: int) -> void:
	var top: int = limit(party)
	for one: Guest in guests:
		# Up to the first step of the limit's level, never back: the limit may have gone home, or away in a trade.
		var room: int = maxi(0, (top - one.fighter.level) * BattleRules.XP_PER_LEVEL - one.fighter.xp - one.learned)
		one.learned += mini(xp, room)


# ---- bringing and picking up ----

## Why titan `uid` cannot be left here ("" when it can).
static func bring_problem(party: Party, uid: String) -> String:
	var at: int = party.index_of(uid)
	if at < 0:
		return NOT_HERE
	if party.fighters.size() <= 1:
		return LAST_ONE
	if party.daycare.beds_free() <= 0:
		return FULL
	var others: Array[Fighter] = party.fighters.filter(func(f: Fighter) -> bool: return f.uid != uid)
	if not others.slice(0, BattleRules.TEAM_SIZE).any(func(f: Fighter) -> bool: return f.is_up()):
		return NEEDS_FIGHTER
	var top: int = 1
	for f: Fighter in others:
		top = maxi(top, f.level)
	if party.fighters[at].level >= top:
		return STRONGEST % party.fighters[at].title()
	return ""


## Leaves titan `uid` here and writes the save. "" when it worked, else why not (and nothing changed). Whoever is next in the
## party moves up; the one in front stays one that can fight.
static func bring(party: Party, uid: String) -> String:
	var problem: String = bring_problem(party, uid)
	if not problem.is_empty():
		return problem
	var before: Array[String] = _order(party)
	var fighter: Fighter = party.take_fighter(uid)
	var one := Guest.new()
	one.fighter = fighter
	party.daycare.guests.append(one)
	for i: int in party.team().size():
		if party.fighters[i].is_up():
			var front: Fighter = party.fighters[i]
			party.fighters.remove_at(i)
			party.fighters.push_front(front)
			break
	if party.persist() == OK:
		return ""
	# By who they are: the write may have taken in another copy's changes before it failed.
	party.daycare.guests.erase(party.daycare.guest(uid))
	if party.index_of(uid) < 0:
		party.fighters.append(fighter)
	_put_in_order(party, before)
	party.put()  # Out of the save's memory too: the next write that works would bring it here after all.
	return NOT_SAVED


## What came of a pick-up.
class PickUp:
	extends RefCounted
	## Why it did not work ("" when it did; then the rest holds).
	var problem: String = ""
	## The titan as it is home again: on the team when there is room, else with the others (Party.on_team).
	var fighter: Fighter
	var levels: int = 0
	var paid: int = 0
	## What it was when it came.
	var from_id: String = ""
	var from_level: int = 0

	func evolved() -> bool:
		return fighter != null and fighter.id != from_id


## Takes titan `uid` home with the levels the player's coins pay for (Guest.levels_for), and writes the save.
static func pick_up(party: Party, uid: String) -> PickUp:
	var out := PickUp.new()
	var one: Guest = party.daycare.guest(uid)
	if one == null:
		out.problem = NOT_HERE
		return out
	out.levels = one.levels_for(party.coins)
	out.paid = out.levels * COINS_A_LEVEL
	out.from_id = one.fighter.id
	out.from_level = one.fighter.level
	out.fighter = one.grown(party.titans, out.levels)
	# The whole stay counts, even if the player cannot pay for all the levels.
	out.fighter.befriend(one.learned)
	var at: int = party.daycare.guests.find(one)
	party.daycare.guests.remove_at(at)
	party.fighters.append(out.fighter)
	party.coins -= out.paid
	if party.persist() == OK:
		return out
	var home: int = party.index_of(uid)
	if home >= 0:
		party.fighters.remove_at(home)
	if party.daycare.guest(uid) == null:
		party.daycare.guests.insert(mini(at, party.daycare.guests.size()), one)
	party.coins += out.paid
	party.put()
	out.problem = NOT_SAVED
	return out


static func _order(party: Party) -> Array[String]:
	var out: Array[String] = []
	for f: Fighter in party.fighters:
		out.append(f.uid)
	return out


static func _put_in_order(party: Party, uids: Array[String]) -> void:
	var sorted: Array[Fighter] = []
	for uid: String in uids:
		var at: int = party.index_of(uid)
		if at >= 0:
			sorted.append(party.fighters[at])
	for f: Fighter in party.fighters:
		if not uids.has(f.uid):
			sorted.append(f)
	party.fighters = sorted


# ---- the save ----

## Sets the field (Party._put). A save that never had anyone here gains none.
func put(save: GameSave) -> void:
	if guests.is_empty() and _unreadable.is_empty() and (_raw != null or save.get_field(FIELD) == null):
		return
	var old: Variant = save.get_field(FIELD)
	var data: Dictionary = (old as Dictionary).duplicate() if old is Dictionary else {}
	var list: Array = []
	for one: Guest in guests:
		list.append(one.to_dict())
	list.append_array(_unreadable)
	data["titans"] = list
	save.set_field(FIELD, data)


## The write worked.
func saved() -> void:
	_remember()


## Another copy of the game wrote the file first (Party._merge, after it merged the fighters). Whoever only one copy brought
## or picked up is where that copy left them; what a titan learned adds up. One that is with the player is not here too.
func merge(party: Party, theirs: Daycare) -> void:
	var all: Array[Guest] = []
	for other: Guest in theirs.guests:
		var uid: String = other.fighter.uid
		var mine: Guest = guest(uid)
		if mine == null and _base.has(uid):
			continue  # Picked up here.
		if mine != null:
			other.fighter.friendship = maxi(other.fighter.friendship, mine.fighter.friendship)
			other.learned = maxi(other.learned, other.learned + mine.learned - _base.get(uid, 0))
		all.append(other)
	for mine: Guest in guests:
		if theirs.guest(mine.fighter.uid) == null and not _base.has(mine.fighter.uid):
			all.append(mine)  # Brought here meanwhile.
	guests = all.filter(func(one: Guest) -> bool: return party.index_of(one.fighter.uid) < 0)
	_unreadable = theirs._unreadable
	_raw = theirs._raw


## The titans that stay here in a save's data (GameSave.read_file, or one of its fields), as their "fighters" entries.
static func entries_in(field: Variant) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not field is Dictionary or not (field as Dictionary).get("titans") is Array:
		return out
	for entry: Variant in (field as Dictionary)["titans"]:
		if entry is Dictionary and (entry as Dictionary).get("fighter") is Dictionary:
			out.append((entry as Dictionary)["fighter"])
	return out
