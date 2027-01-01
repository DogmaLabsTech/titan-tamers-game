class_name Fighter
extends RefCounted
## One titan that can fight: the player's (kept in the save) or a wild or gym one (only for the
## fight). Health is kept as `hurt`, the damage taken, so it stays right through level-ups.

## The save's own field for a dark titan (GameTitans.Titan.dark). A plain one has none, so an old save stays as it was,
## and a game from before the dark ones keeps it in `extra` and shows the plain titan.
const DARK_FIELD: String = "dark"
## A metre walked together is one point.
const PER_HEART: int = 500
const FULL_HEARTS: int = 5
const HELLO: int = 30
const HEALED: int = 50
const WON: int = 100

var uid: String = ""
var id: String = ""
var nickname: String = ""
var level: int = 1
var xp: int = 0
var hurt: int = 0
var friendship: int = 0
## A note to give once the change is saved.
var new_heart: bool = false
## Fields this version does not know, kept as they were.
var extra: Dictionary = {}
var species: GameTitans.Titan
## The species it was before it grew, since it was read (Party keeps them in the Titan-dex's list; not saved here).
var grown_from: Array[String] = []


## `species_id` may be a dark one's (GameTitans.Titan.look_id).
static func make(titans: GameTitans, species_id: String, at_level: int) -> Fighter:
	var found: GameTitans.Titan = titans.get_titan(species_id)
	if found == null:
		return null
	var f := Fighter.new()
	f.uid = "%x%08x" % [int(Time.get_unix_time_from_system()), randi()]
	f.id = found.id
	f.species = found
	f.level = clampi(at_level, 1, BattleRules.MAX_LEVEL)
	return f


## A fighter from its save entry, or null when the entry cannot be used (it is then kept as it is).
static func from_dict(titans: GameTitans, raw: Variant) -> Fighter:
	if not raw is Dictionary or not (raw as Dictionary).get("id") is String:
		return null
	var entry: Dictionary = (raw as Dictionary).duplicate()
	var found: GameTitans.Titan = titans.get_titan(entry["id"])
	if found == null:
		return null
	var f := Fighter.new()
	f.species = titans.dark_of(found.id) if entry.get(DARK_FIELD) is bool and entry[DARK_FIELD] else found
	f.id = found.id
	f.uid = str(entry.get("uid", ""))
	var nick: Variant = entry.get("nickname", "")
	f.nickname = nick if nick is String else ""
	f.level = clampi(_number(entry.get("level"), 1), 1, BattleRules.MAX_LEVEL)
	f.xp = clampi(_number(entry.get("xp"), 0), 0, BattleRules.XP_PER_LEVEL - 1)
	f.hurt = clampi(_number(entry.get("hurt"), 0), 0, f.max_hp())
	f.friendship = clampi(_number(entry.get("friendship"), 0), 0, FULL_HEARTS * PER_HEART)
	if f.uid.is_empty():
		f.uid = "%x%08x" % [int(Time.get_unix_time_from_system()), randi()]
	for key: String in ["id", "uid", "nickname", "level", "xp", "hurt", "friendship"]:
		entry.erase(key)
	if entry.get(DARK_FIELD) is bool:  # anything else is not this version's: kept as it is
		entry.erase(DARK_FIELD)
	f.extra = entry
	return f


static func _number(value: Variant, default: int) -> int:
	return int(value) if value is float or value is int else default


func to_dict() -> Dictionary:
	var out: Dictionary = extra.duplicate()
	out.merge({"uid": uid, "id": id, "nickname": nickname, "level": level, "xp": xp, "hurt": hurt}, true)
	out["friendship"] = friendship
	if species.dark:
		out[DARK_FIELD] = true
	return out


func title() -> String:
	return species.name if nickname.is_empty() else nickname


func hearts() -> int:
	return floori(float(friendship) / PER_HEART)


## True on the step that fills a heart.
func befriend(points: int) -> bool:
	var before: int = hearts()
	friendship += clampi(points, 0, FULL_HEARTS * PER_HEART - friendship)
	if hearts() == before:
		return false
	new_heart = true
	return true


func max_hp() -> int:
	return BattleRules.stat_at(species.hp, level)


func hp() -> int:
	return maxi(0, max_hp() - hurt)


func health_share() -> float:
	return float(hp()) / float(maxi(1, max_hp()))


func attack() -> int:
	return BattleRules.stat_at(species.atk, level)


func defence() -> int:
	return BattleRules.stat_at(species.def, level)


func is_up() -> bool:
	return hp() > 0


func take(amount: int) -> void:
	hurt = mini(max_hp(), hurt + maxi(0, amount))


## Heals up to `amount`; returns how much it did.
func heal(amount: int) -> int:
	var done: int = clampi(amount, 0, hurt)
	hurt -= done
	return done


## Adds xp, levelling and evolving as it goes. Returns the news lines to tell the player.
func gain_xp(titans: GameTitans, amount: int) -> Array[String]:
	var news: Array[String] = []
	xp += maxi(0, amount)
	while xp >= BattleRules.XP_PER_LEVEL:
		if level >= BattleRules.MAX_LEVEL:
			xp = BattleRules.XP_PER_LEVEL - 1
			break
		xp -= BattleRules.XP_PER_LEVEL
		level += 1
		news.append("%s is now level %d." % [title(), level])
		var next: GameTitans.Titan = titans.get_titan(species.evolves_to) if not species.evolves_to.is_empty() else null
		if next != null and level >= species.evolves_at_level:
			var old: String = title()
			grown_from.append(id)
			species = titans.dark_of(next.id) if species.dark else next  # the dust stays on it as it grows
			id = next.id
			news.append("%s evolved into %s!" % [old, species.name])
	return news
