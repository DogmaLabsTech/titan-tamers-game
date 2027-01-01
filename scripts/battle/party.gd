class_name Party
extends RefCounted
## The player's fighting titans, coins, Tamer Balls, badges, bag and story flags, in the save's own
## top-level fields ("fighters", "coins", "balls", "badges", "bag", "flags"). The first TEAM_SIZE
## fighters are the team; the rest are at home. The save's "titans" (the collection the cards go
## into) is never touched, and nothing is written until the player does something here, so an old
## save stays as it was.
##
## The API later parts of the game use (change it, write it with persist()):
##   has_flag(name) / set_flag(name)     story progress: a set of names, never taken away
##   item_count(id) / add_item(id, n) / take_item(id, n)   the bag (item ids: GameItems); the Tamer
##                                       Ball's count is `balls` (the "balls" field), the rest "bag"
##   buy(id, n)                          pays GameItems.price(id) each and adds them; false if short
##   place / set_place(d)                where the tamer stood (GamePlaces.clean's shape; {} for none)
##   swap(a, b) / rename(i, name) / use_item(id, i)   the pause menu's team changes (false: refused)
##   take_fighter(uid)                   takes a fighter away (a trade); it stays away when persist() merges
##   daycare                             the titans that stay at the Titan Daycare (Daycare; the "daycare" field)
##   persist_with(put_more)              persist(), with put_more(save) setting more fields into the same write
## "kinds_had" lists every species the player ever had, for the Titan-dex (DexBook.caught_ids).
## "bag" is {item id: count} and "flags" a list of names. Neither is written until it holds something
## (or the save already had it). Two copies of the game writing the save keep both copies' changes
## (persist() merges): flags add up, each item's count moves by what this copy used or got.

## The longest nickname, in letters.
const NAME_LONGEST: int = 12

var save: GameSave
var titans: GameTitans
var fighters: Array[Fighter] = []
var coins: int = BattleRules.START_COINS
var balls: int = BattleRules.START_BALLS
var badges: Array[String] = []
## Story progress (has_flag/set_flag).
var flags: Array[String] = []
## Item id -> how many (not the balls: those are `balls`). Never below zero.
var bag: Dictionary[String, int] = {}
## Where the tamer stood when the game was left (GamePlaces.clean's shape), {} for none or a bad one.
## The "place" field is written once there is one; a bad one stays in the file until then.
var place: Dictionary = {}
## Every species the player ever had, as a set (DexBook.HAD_FIELD): only ever grows, for the Titan-dex.
var kinds_had: Dictionary[String, bool] = {}
var album := TamerAlbum.new()
## The secret quests: a section of the save of their own (QuestLog).
var quests := QuestLog.new()
## The titans that stay at the Titan Daycare: not among `fighters` while they are there.
var daycare := Daycare.new()
## The hero's clothes (Wardrobe; the "clothes" field).
var clothes := Wardrobe.new()
## Fighter entries this version cannot use, written back unchanged.
var _unreadable: Array = []
## What the file held when it was last read or written, to merge another copy's changes.
var _base_coins: int = 0
var _base_balls: int = 0
var _base_fighters: Dictionary = {}
## The uids the file listed at the last read (a starter made in memory is not one of them).
var _base_in_file: Dictionary = {}
var _base_bag: Dictionary[String, int] = {}
var _base_place: Dictionary = {}
## Bag entries whose count is not a number, and flag entries that are not text: written back unchanged.
var _bag_unreadable: Dictionary = {}
var _flags_unreadable: Array = []
## A "bag" or "flags" field of the wrong kind (not an object, not a list): kept and written back as it
## was until there is something of this game's to put there (null: none).
var _bag_raw: Variant = null
var _flags_raw: Variant = null
## During persist_with(): sets more fields into the save before each write (called again after a merge).
var _put_more: Callable = Callable()


static func open(game_save: GameSave, game_titans: GameTitans) -> Party:
	var party := Party.new()
	party.save = game_save
	party.titans = game_titans
	party.read()
	HeroClothes.outfit = party.clothes.worn
	return party


## Reads the party from the loaded save. A player with no fighter gets the starter (in memory: it is
## written with the first change).
func read() -> void:
	fighters.clear()
	badges.clear()
	_unreadable.clear()
	kinds_had = DexBook.caught_ids(save, titans)
	quests = QuestLog.read(save)
	_read_bag_and_flags()
	coins = _count("coins", BattleRules.START_COINS)
	balls = _count("balls", BattleRules.START_BALLS)
	var raw_badges: Variant = save.get_field("badges", [])
	if raw_badges is Array:
		for badge: Variant in raw_badges:
			if badge is String:
				badges.append(badge)
	place = GamePlaces.clean(save.get_field("place"), opened())
	var raw: Variant = save.get_field("fighters", [])
	if raw != null and not raw is Array:
		_unreadable.append(raw)  # Not a list: keep it rather than write over it.
	if raw is Array:
		for entry: Variant in raw:
			var f: Fighter = Fighter.from_dict(titans, entry)
			if f == null:
				_unreadable.append(entry)
			else:
				# An old lead has come a long way already. Even zero is saved from now on.
				if fighters.is_empty() and not entry.has("friendship") and f.level >= 20:
					f.friendship = (3 if f.level >= 30 else 2) * Fighter.PER_HEART
				fighters.append(f)
	if fighters.is_empty():
		var starter: Fighter = Fighter.make(titans, BattleRules.STARTER[0], BattleRules.STARTER[1])
		if starter != null:
			starter.uid = "starter"
			starter.xp = BattleRules.STARTER[2]
			fighters.append(starter)
	# A team that is all down (the game was closed at the wrong moment) wakes up healed.
	if not has_healthy():
		heal_all()
	album = TamerAlbum.read(self)
	daycare = Daycare.read(self)
	clothes = Wardrobe.read(save)
	_remember()


func _read_bag_and_flags() -> void:
	flags.clear()
	bag.clear()
	_bag_unreadable.clear()
	_flags_unreadable.clear()
	_bag_raw = null
	_flags_raw = null
	var raw_flags: Variant = save.get_field("flags", [])
	if raw_flags is Array:
		for flag: Variant in raw_flags:
			if flag is String and not flags.has(flag):
				flags.append(flag)
			elif not flag is String:
				_flags_unreadable.append(flag)
	elif raw_flags != null:
		push_warning("Party: the save's flags are not a list; they are read as none")
		_flags_raw = raw_flags
	var raw_bag: Variant = save.get_field("bag", {})
	if raw_bag is Dictionary:
		for key: Variant in raw_bag:
			var value: Variant = (raw_bag as Dictionary)[key]
			if key is String and (value is float or value is int) and int(value) > 0:
				bag[key] = int(value)
			else:
				_bag_unreadable[key] = value  # Kept and written back as it was (a count of 0 too).
	elif raw_bag != null:
		push_warning("Party: the save's bag is not a list of items; it is read as empty")
		_bag_raw = raw_bag


func _remember() -> void:
	quests.remember()
	_base_coins = coins
	_base_balls = balls
	_base_bag = bag.duplicate()
	_base_place = place.duplicate()
	_base_fighters.clear()
	for f: Fighter in fighters:
		_base_fighters[f.uid] = f.to_dict()
	_base_in_file.clear()
	var listed: Variant = save.get_field("fighters", [])
	if listed is Array:
		for entry: Variant in listed:
			if entry is Dictionary and (entry as Dictionary).get("uid") is String:
				_base_in_file[(entry as Dictionary)["uid"]] = true


func _count(key: String, default: int) -> int:
	var value: Variant = save.get_field(key, default)
	return maxi(0, int(value)) if value is float or value is int else default


func team() -> Array[Fighter]:
	return fighters.slice(0, BattleRules.TEAM_SIZE)


## The titans that are not on the team (they live in Glimmerland: scripts/dex/land/titan_land.gd).
func at_home() -> Array[Fighter]:
	return fighters.slice(BattleRules.TEAM_SIZE)


## Where the fighter with this uid stands in `fighters` (-1: they have none).
func index_of(uid: String) -> int:
	for i: int in fighters.size():
		if fighters[i].uid == uid:
			return i
	return -1


func on_team(uid: String) -> bool:
	var at: int = index_of(uid)
	return at >= 0 and at < BattleRules.TEAM_SIZE


func has_healthy() -> bool:
	return team().any(func(f: Fighter) -> bool: return f.is_up())


func heal_all() -> void:
	for f: Fighter in fighters:
		f.hurt = 0


func buy_balls(count: int) -> bool:
	return buy(GameItems.TAMER_BALL, count)


## The places this player can stand in (GamePlaces.reachable: Hearthfield, each whose road is open, and those
## behind an open star gate).
func opened() -> Array[String]:
	return GamePlaces.reachable(badges, flags)


func has_flag(flag: String) -> bool:
	return quests.has(flag) if QuestLog.owns(flag) else flags.has(flag)


## Marks a moment of the story as done (written with the next persist()).
func set_flag(flag: String) -> void:
	if QuestLog.owns(flag):
		quests.set_flag(flag)
		return
	if not flag.is_empty() and not flags.has(flag):
		flags.append(flag)


## How many of an item the player has (the Tamer Ball's is `balls`).
func item_count(id: String) -> int:
	if id == GameItems.TAMER_BALL:
		return balls
	return bag.get(id, 0)


## Adds `count` of an item. False (and nothing changes) for a count below one.
func add_item(id: String, count: int = 1) -> bool:
	if count <= 0 or id.is_empty():
		return false
	if id == GameItems.TAMER_BALL:
		balls += count
	else:
		bag[id] = item_count(id) + count
	return true


## Takes `count` of an item away. False (and nothing changes) when there are not that many.
func take_item(id: String, count: int = 1) -> bool:
	if count <= 0 or item_count(id) < count:
		return false
	if id == GameItems.TAMER_BALL:
		balls -= count
	elif bag[id] == count:
		bag.erase(id)
	else:
		bag[id] -= count
	return true


## Buys `count` of an item at its GameItems price. False (and nothing changes) without the coins.
func buy(id: String, count: int = 1) -> bool:
	if not GameItems.has(id) or count <= 0 or coins < count * GameItems.price(id):
		return false
	coins -= count * GameItems.price(id)
	add_item(id, count)
	return true


## Takes the fighter with `uid` out of the party (a trade gives it away). Null (and nothing changes)
## when there is none, or it is the last one: a player always keeps one fighter.
func take_fighter(uid: String) -> Fighter:
	if fighters.size() <= 1:
		return null
	for i: int in fighters.size():
		if fighters[i].uid == uid:
			var f: Fighter = fighters[i]
			fighters.remove_at(i)
			return f
	return null


## The healer: everyone healed, and balls for a player who has none and cannot buy one. Returns the
## balls given.
func visit_healer() -> int:
	for f: Fighter in fighters:
		if f.hurt > 0:
			f.befriend(Fighter.HEALED)
	heal_all()
	if balls > 0 or coins >= GameItems.price(GameItems.TAMER_BALL):
		return 0
	balls = BattleRules.HEALER_GIFT
	return BattleRules.HEALER_GIFT


## Keeps where the tamer stands (written with the next persist()). A place GamePlaces.clean refuses
## is not kept: false.
func set_place(where: Dictionary) -> bool:
	var cleaned: Dictionary = GamePlaces.clean(where, opened())
	if cleaned.is_empty():
		return false
	place = cleaned
	return true


## Why fighters `a` and `b` cannot trade places ("" when they can). The team (the first TEAM_SIZE)
## must keep a healthy titan in front: a swap that puts a worn-out one there is refused, unless the
## one in front stays the same.
func swap_problem(a: int, b: int) -> String:
	if a < 0 or b < 0 or a >= fighters.size() or b >= fighters.size() or a == b:
		return "Pick another titan."
	var front_now: Fighter = fighters[0]
	var front_after: Fighter = fighters[b] if a == 0 else (fighters[a] if b == 0 else front_now)
	if front_after != front_now and not front_after.is_up():
		return "%s is worn out. The titan in front must be ready to fight." % front_after.title()
	return ""


## Fighters `a` and `b` trade places (in the team, or one in the team and one at home). False (and
## nothing changes) when swap_problem() says why not.
func swap(a: int, b: int) -> bool:
	if not swap_problem(a, b).is_empty():
		return false
	var first: Fighter = fighters[a]
	fighters[a] = fighters[b]
	fighters[b] = first
	return true


## Gives fighter `index` a nickname (spaces trimmed, at most NAME_LONGEST letters; empty gives back
## its species name). False for an index that is not a fighter.
func rename(index: int, nickname: String) -> bool:
	if index < 0 or index >= fighters.size():
		return false
	var cleaned: String = nickname.strip_edges().substr(0, NAME_LONGEST).strip_edges()
	fighters[index].nickname = "" if cleaned == fighters[index].species.name else cleaned
	return true


## Why `item` cannot be used on fighter `index` outside a fight ("" when it can).
func item_problem(item: String, index: int) -> String:
	if item_count(item) <= 0:
		return "You have none."
	var target: Fighter = fighters[index] if index >= 0 and index < fighters.size() else null
	match GameItems.effect(item):
		"heal":
			if target == null:
				return "Pick a titan."
			if not target.is_up():
				return "Worn out: it needs a Wake-Up Berry."
			if target.hurt <= 0:
				return "Already healthy."
		"wake":
			if target == null:
				return "Pick a titan."
			if target.is_up():
				return "Only for a worn-out titan."
		"luck":
			return "Only in a fight."
		_:
			return "For catching wild titans."
	return ""


## Uses `item` on fighter `index` outside a fight (Potions, the Big Potion, the Wake-Up Berry). Returns
## what happened in words, or "" (and nothing changes) when item_problem() says why not.
func use_item(item: String, index: int) -> String:
	if not item_problem(item, index).is_empty():
		return ""
	var target: Fighter = fighters[index]
	take_item(item)
	target.befriend(Fighter.HEALED)
	if GameItems.effect(item) == "wake":
		target.hurt = target.max_hp() - ceili(target.max_hp() * GameItems.amount(item))
		return "%s is up again!" % target.title()
	var got: int = target.heal(ceili(target.max_hp() * GameItems.amount(item)))
	return "%s got %d health back." % [target.title(), got]
## persist(), with `put_more` (a func taking the GameSave) setting more fields into the very same
## write. When another copy wrote the file meanwhile, put_more is called again on the freshly read
## save, so it can merge its own fields too.
func persist_with(put_more: Callable) -> Error:
	_put_more = put_more
	var result: Error = persist()
	_put_more = Callable()
	return result


## Writes the party into the save. When another copy of the game wrote the file since it was read,
## it reads the file again, adds this copy's changes to what is there, and writes once more.
func persist() -> Error:
	_put()
	var result: Error = write()
	if result == ERR_FILE_ALREADY_IN_USE:
		push_warning("Party: the save changed on disk; reading it again and writing the party into it")
		var reloaded: Error = save.load_game()
		# A damaged file has nothing to merge (it loads an older backup or nothing): write what we
		# have; the damaged file is kept aside.
		if reloaded == OK:
			_merge()
		else:
			push_warning("Party: reading the save again gave %s" % error_string(reloaded))
		_put()
		result = write()
	if result != OK:
		push_warning("Party: could not save (%s)" % error_string(result))
		return result
	_remember()
	return OK


## The last step, after put() and any cards from a pack. Only a write that worked gives a note.
func write() -> Error:
	album.put(self)
	var result: Error = save.save_game()
	if result == OK:
		album.saved(save)
		for f: Fighter in fighters:
			if f.new_heart:
				f.new_heart = false
				StickerNote.show_for(save, f.title())
		daycare.saved()
		clothes.saved()
	return result


## Takes in the freshly read file: coins and balls move by what this copy won or spent, badges add
## up, a fighter this copy did not change is taken as the file has it (or goes, when the other copy
## took it away), one only the file has joins (unless this copy took it away: take_fighter), and entries this version cannot use stay. Fighters are changed in place (a fight holds them).
func _merge() -> void:
	var theirs := Party.new()
	theirs.save = save
	theirs.titans = titans
	theirs.read()
	album.merge(theirs.album)
	quests.merge(theirs.quests)
	coins = maxi(0, theirs.coins + coins - _base_coins)
	balls = maxi(0, theirs.balls + balls - _base_balls)
	for badge: String in theirs.badges:
		if not badges.has(badge):
			badges.append(badge)
	for flag: String in theirs.flags:
		if not flags.has(flag):
			flags.append(flag)
	var merged_bag: Dictionary[String, int] = {}
	for id: String in _keys_of([theirs.bag, bag, _base_bag]):
		var count: int = theirs.bag.get(id, 0) + bag.get(id, 0) - _base_bag.get(id, 0)
		if count > 0:
			merged_bag[id] = count
	bag = merged_bag
	# Where this copy's tamer stands wins; unchanged here, the file's is taken.
	if place == _base_place:
		place = theirs.place
	_bag_unreadable = theirs._bag_unreadable
	_flags_unreadable = theirs._flags_unreadable
	_bag_raw = theirs._bag_raw
	_flags_raw = theirs._flags_raw
	_unreadable = theirs._unreadable
	var mine: Dictionary = {}
	for f: Fighter in fighters:
		mine[f.uid] = f
	# One copy may have left a titan at daycare while the other was still walking with it.
	for guest: Daycare.Guest in theirs.daycare.guests:
		var here: Fighter = mine.get(guest.fighter.uid)
		if here != null:
			guest.fighter.friendship = maxi(here.friendship, guest.fighter.friendship)
			here.friendship = guest.fighter.friendship
	var raw: Variant = save.get_field("fighters", [])
	if not raw is Array:
		return
	var in_file: Dictionary = {}
	for entry: Variant in raw:
		var other: Fighter = Fighter.from_dict(titans, entry)
		if other == null:
			continue
		in_file[other.uid] = true
		if not mine.has(other.uid):
			var staying: Daycare.Guest = daycare.guest(other.uid)
			if staying != null:
				staying.fighter.friendship = maxi(staying.fighter.friendship, other.friendship)
			if not _base_fighters.has(other.uid):
				fighters.append(other)
			continue
		var f: Fighter = mine[other.uid]
		if _unchanged(f):
			f.species = other.species
			f.id = other.id
			f.nickname = other.nickname
			f.level = other.level
			f.xp = other.xp
			f.hurt = other.hurt
		f.friendship = maxi(f.friendship, other.friendship)
	# The other copy took a fighter away (a trade) that this copy has not changed: it goes here too.
	# Only one the file listed before: a starter made in memory was never in the file.
	fighters = fighters.filter(func(f: Fighter) -> bool:
		return in_file.has(f.uid) or not _base_in_file.has(f.uid) or not _unchanged(f))
	daycare.merge(self, theirs.daycare)
	clothes.merge(theirs.clothes)


## Walking alone must not undo a rename or bring back a titan the other copy traded away.
func _unchanged(f: Fighter) -> bool:
	if not _base_fighters.has(f.uid):
		return false
	var now: Dictionary = f.to_dict()
	now["friendship"] = _base_fighters[f.uid]["friendship"]
	return now == _base_fighters[f.uid]


func walked_together() -> bool:
	return not fighters.is_empty() and fighters[0].friendship > _base_fighters.get(fighters[0].uid, {}).get("friendship", 0)


static func _keys_of(lists: Array) -> Array[String]:
	var out: Array[String] = []
	for d: Dictionary in lists:
		for key: String in d:
			if not out.has(key):
				out.append(key)
	return out


## Puts the party into the loaded save, not yet written (persist() writes it; PackOpening.buy puts
## it and the cards into one write).
func put() -> void:
	_put()


func _put() -> void:
	_put_kinds_had()
	quests.put(save)
	var list: Array = []
	for f: Fighter in fighters:
		list.append(f.to_dict())
	list.append_array(_unreadable)
	save.set_field("fighters", list)
	daycare.put(save)
	clothes.put(save)
	save.set_field("coins", coins)
	save.set_field("balls", balls)
	save.set_field("badges", badges.duplicate())
	if not place.is_empty():
		save.set_field("place", place.duplicate())
	# Only once there is something to keep, so an old save gains no empty fields; a field of the
	# wrong kind stays as it was until this game has something to put there.
	if flags.is_empty() and _flags_raw != null:
		save.set_field("flags", _flags_raw)
	elif not flags.is_empty() or not _flags_unreadable.is_empty() or save.get_field("flags") != null:
		var flag_list: Array = []
		flag_list.append_array(flags)
		flag_list.append_array(_flags_unreadable)
		save.set_field("flags", flag_list)
	if bag.is_empty() and _bag_raw != null:
		save.set_field("bag", _bag_raw)
	elif not bag.is_empty() or not _bag_unreadable.is_empty() or save.get_field("bag") != null:
		var items: Dictionary = _bag_unreadable.duplicate()
		for id: String in bag:
			items[id] = bag[id]
		save.set_field("bag", items)
	if _put_more.is_valid():
		_put_more.call(save)


## Adds what the save holds (before this write changes it) and what the fighters are and were to the list of kinds.
## An entry this version does not know stays in it; a field that is not a list stays as it was.
func _put_kinds_had() -> void:
	kinds_had.merge(DexBook.caught_ids(save, titans))
	for f: Fighter in fighters:
		kinds_had[f.id] = true
		for id: String in f.grown_from:
			kinds_had[id] = true
	var raw: Variant = save.get_field(DexBook.HAD_FIELD, [])
	if not raw is Array:
		return
	var list: Array = (raw as Array).duplicate()
	for id: String in kinds_had:
		if not list.has(id):
			list.append(id)
	save.set_field(DexBook.HAD_FIELD, list)
