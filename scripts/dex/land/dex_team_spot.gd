class_name DexTeamSpot
extends PanelContainer
## What stands over the hologram on a titan's page (DexDetail.team_slot): whether this one of the player's own is on the team
## or lives in Glimmerland, and beside it the button that has it trade places (TeamSwap). On a kind's page in the book it says how
## many of it they have, and the button leads to them in Glimmerland. A kind they own only as a card says so: cards cannot fight. One that grew up or was traded away is said to have been theirs.

const JOIN: String = "Put on my team"
const LEAVE: String = "Swap out"
const FIND: String = "Go to it"
const ONLY_CARD: String = "You have its card. Catch one to play with it!"
const HAD_ONE: String = "You had one before. It is still in your book!"

var page: DexDetail
var party: Party
## The one it is about ("" on a kind's page: then the strongest of it, for the way to Glimmerland).
var uid: String = ""
## Beside this plate in the slot, so that the page's d-pad finds it.
var button: Button
var _swaps: bool = false
var _on_swap: Callable
var _on_find: Callable
var _flag: TextureRect
var _hearts: FriendshipHearts
var _words: Label


## Puts it on `on_page`. swap(uid) asks who trades places; find(uid) goes to it in Glimmerland (Callable() where one is there already).
static func put(on_page: DexDetail, of_party: Party, swap: Callable, find: Callable = Callable()) -> DexTeamSpot:
	var spot := DexTeamSpot.new()
	spot.name = "TeamSpot"
	spot.page = on_page
	spot.party = of_party
	spot._on_swap = swap
	spot._on_find = find
	spot._build()
	on_page.team_slot.add_theme_constant_override("separation", 10)
	on_page.team_slot.add_child(spot)
	on_page.team_slot.add_child(spot.button)
	return spot


func _build() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var back: StyleBoxFlat = TeamLook.face(Color(TeamLook.NIGHT, 0.75), 20)
	back.content_margin_left = 14.0
	back.content_margin_right = 12.0
	add_theme_stylebox_override("panel", back)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 10)
	add_child(row)
	_flag = TeamLook.picture("flag", 36.0)
	row.add_child(_flag)
	_hearts = FriendshipHearts.make(26.0)
	row.add_child(_hearts)
	_words = TeamLook.light("Words", "", 26)
	_words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_words.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_words.add_theme_constant_override("line_spacing", -6)
	row.add_child(_words)
	button = Button.new()
	button.name = "TeamButton"
	button.theme_type_variation = &"SunButton"
	button.custom_minimum_size = Vector2(0.0, DexPageParts.SLOT_TALL)
	button.add_theme_font_size_override("font_size", 27)
	button.add_theme_stylebox_override("focus", DexLook.dark_ring())
	button.pressed.connect(func() -> void: (_on_swap if _swaps else _on_find).call(uid))


## About this one of the player's own.
func show_fighter(which: Fighter) -> void:
	uid = which.uid
	_swaps = true
	var on_team: bool = party.on_team(uid)
	_hearts.show_for(which if on_team else null)
	_say("On your team" if on_team else "Lives in %s" % TeamSwap.LAND, "" if on_team else "home")
	button.text = LEAVE if on_team else JOIN
	button.visible = TeamSwap.can_swap(party, uid)
	page.team_slot.visible = true
	page.relink()


## About a kind: how many of it they have, and where. `caught`: it is in the book as theirs.
func show_kind(species: String, caught: bool) -> void:
	_swaps = false
	var ones: Array[Fighter] = party.fighters.filter(func(f: Fighter) -> bool: return f.species.id == species)
	ones.sort_custom(func(a: Fighter, b: Fighter) -> bool: return a.level > b.level)
	uid = ones[0].uid if not ones.is_empty() else ""
	# The book leads to this very one in Glimmerland.
	_hearts.show_for(ones[0] if party.on_team(uid) else null)
	button.visible = not ones.is_empty() and _on_find.is_valid()
	button.text = FIND
	if ones.is_empty():
		_say(ONLY_CARD if DexBook.owned_ids(party.save).has(species) else HAD_ONE, "")
	else:
		_say("You have one" if ones.size() == 1 else "You have %d" % ones.size(), "" if _hearts.visible else "tick")
	page.team_slot.visible = caught
	page.relink()


func _say(text: String, icon_name: String) -> void:
	_words.text = text
	_flag.visible = not icon_name.is_empty()
	if _flag.visible:
		_flag.texture = TeamLook.icon(icon_name)
