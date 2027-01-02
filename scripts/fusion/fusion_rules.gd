class_name FusionRules
extends RefCounted
## What the Fusion Lab may do, worked out from the party and data/fusions.json (GameTitans.fusions): which titans of the player go
## into a mix, why a mix cannot be made now, and making it. No nodes here, so the tests can check it directly.
## The two titans that go in are only copied: they stay the player's, just as they were, so nobody can lose a titan here. What a
## fusion costs is coins (GameTitans.fusion_cost). A player has one of each mix at a time.
## In the save a fused titan is a fighter like any other ("fighters", its own species id) with one field more, FROM_FIELD: the two
## species it was made of. A game from before the lab does not know the species: Party keeps such a fighter in the file untouched.

const FROM_FIELD: String = "fused_from"
const NO_BADGE: String = "The lab opens for tamers with the %s."
const NEEDS: String = "You need %s for this one."
const HAVE_ONE: String = "You already have %s!"
const COINS: String = "It takes %d coins. You have %d."


## The player's fighter that goes into the pod for species `id`: the strongest of them, or null.
static func donor(party: Party, id: String) -> Fighter:
	var best: Fighter = null
	for f: Fighter in party.fighters:
		if f.id == id and (best == null or f.level > best.level):
			best = f
	return best


## True when the player has a titan of species `id`.
static func has(party: Party, id: String) -> bool:
	return party.fighters.any(func(f: Fighter) -> bool: return f.id == id)


## True when the player has one, with them or at the Titan Daycare: one of each mix at a time counts both.
static func owns(party: Party, id: String) -> bool:
	return has(party, id) or party.daycare.guests.any(func(one: Daycare.Guest) -> bool: return one.fighter.id == id)


## The two that go into `mix`, in its own order (null for one the player does not have).
static func donors(party: Party, mix: GameTitans.Titan) -> Array[Fighter]:
	return [donor(party, mix.fused_from[0]), donor(party, mix.fused_from[1])]


static func open_for(party: Party) -> bool:
	return party.titans.fusion_badge.is_empty() or party.badges.has(party.titans.fusion_badge)


## Why the lab is closed ("" when it is open).
static func why_closed(party: Party) -> String:
	if open_for(party):
		return ""
	var gym: Dictionary = GameGyms.GYMS.get(party.titans.fusion_badge, {})
	return NO_BADGE % str(gym.get("badge_name", "badge"))


## Why `mix` cannot be made now ("" when it can).
static func problem(party: Party, mix: GameTitans.Titan) -> String:
	if not open_for(party):
		return why_closed(party)
	if owns(party, mix.id):
		return HAVE_ONE % mix.name
	var missing: PackedStringArray = []
	for id: String in mix.fused_from:
		if donor(party, id) == null:
			missing.append(party.titans.get_titan(id).name)
	if not missing.is_empty():
		return NEEDS % " and ".join(missing)
	if party.coins < party.titans.fusion_cost:
		return COINS % [party.titans.fusion_cost, party.coins]
	return ""


## The level a fusion comes out at: halfway between the two.
static func level_of(two: Array[Fighter]) -> int:
	return clampi(floori((two[0].level + two[1].level) / 2.0), 1, BattleRules.MAX_LEVEL)


## Makes `mix`: the coins go, the new titan joins (the team when there is room, else Glimmerland), its card goes into the binder,
## all in one write. Returns the new fighter, or null (and nothing changes, in memory or in the file) when problem() says why not or
## the save could not be written.
static func make(party: Party, mix: GameTitans.Titan) -> Fighter:
	if not problem(party, mix).is_empty():
		return null
	var made: Fighter = Fighter.make(party.titans, mix.id, level_of(donors(party, mix)))
	made.extra[FROM_FIELD] = Array(mix.fused_from)
	party.coins -= party.titans.fusion_cost
	party.fighters.append(made)
	var first: bool = not BinderBook.counts(party.save).has(mix.id)
	var card: GameSave.OwnedTitan = GameSave.OwnedTitan.new(mix.id, "")
	var result: Error = party.persist_with(func(save: GameSave) -> void:
		# Called again when another copy of the game wrote the file meanwhile: the card is in once.
		if first and not save.titans.any(func(owned: GameSave.OwnedTitan) -> bool: return owned.id == mix.id):
			save.titans.append(card)
			BinderBook.add_new(save, [mix.id]))
	if result == OK:
		return made
	push_warning("FusionRules: the fusion could not be saved (%s); nothing was paid" % error_string(result))
	party.save.load_game()  # Back to what the file holds: the coins and the titan were only in memory.
	party.read()
	return null
