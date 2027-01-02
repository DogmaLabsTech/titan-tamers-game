class_name OutfitPage
extends VBoxContainer
## The shop's three places for outfits. The big card keeps or wears one. Replacing one takes another press.

signal changed

var cards: Array[Button] = []
var replace: Array[Button] = []
var _party: Party
var _heading: Label
var _asking: int = -1
var _tab: Button
var _back: Button


func build(party: Party, tab: Button, back: Button) -> void:
	_party = party
	_tab = tab
	_back = back
	add_theme_constant_override("separation", 20)
	_heading = MenuLook.rounded(MenuLook.light("Heading", "My outfits", 36))
	add_child(_heading)
	for i: int in Wardrobe.OUTFITS:
		var row := HBoxContainer.new()
		row.name = "Outfit%d" % (i + 1)
		row.add_theme_constant_override("separation", 20)
		row.size_flags_vertical = Control.SIZE_EXPAND_FILL
		add_child(row)
		var card := Button.new()
		card.name = "Card"
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		card.material = MenuLook.painted(240)
		card.pressed.connect(_pick.bind(i))
		row.add_child(card)
		cards.append(card)
		var other := Button.new()
		other.name = "Replace"
		other.custom_minimum_size = Vector2(158, 100)
		other.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		other.add_theme_font_size_override("font_size", MenuLook.TEXT)
		other.pressed.connect(_ask.bind(i))
		row.add_child(other)
		replace.append(other)


func open() -> void:
	_asking = -1
	show()
	_refresh()
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(cards[0])


func _refresh() -> void:
	_heading.text = "My outfits" if _asking < 0 else "Replace outfit %d?" % (_asking + 1)
	var clothes: Wardrobe = _party.clothes
	for i: int in cards.size():
		var on: Variant = clothes.outfit(i + 1)
		var wearing: bool = on != null and on == clothes.worn
		var card: Button = cards[i]
		for old: Node in card.get_children():
			card.remove_child(old)
			old.queue_free()
		var asking: bool = i == _asking
		replace[i].visible = clothes.kept(i + 1) and not wearing
		replace[i].text = "Cancel" if asking else "Replace"
		var words: String = "Wearing" if wearing else "Wear"
		if asking:
			on = clothes.worn
			words = "Yes"
		elif not clothes.kept(i + 1):
			words = "Keep this outfit"
		elif on == null:
			words = ""
		_fill(card, i + 1, on, words, wearing)
	_link()


func _fill(card: Button, number: int, on: Variant, words: String, wearing: bool) -> void:
	var inside := VBoxContainer.new()
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inside.set_anchors_preset(Control.PRESET_FULL_RECT)
	inside.offset_left = 16
	inside.offset_right = -16
	inside.offset_top = 14
	inside.offset_bottom = -14 - MenuLook.LIP
	inside.alignment = BoxContainer.ALIGNMENT_CENTER
	inside.add_theme_constant_override("separation", 10)
	card.add_child(inside)
	var title := MenuLook.rounded(MenuLook.ink("Title", "Outfit %d" % number, MenuLook.NAME))
	var pill := MenuLook.pill("Action", words, MenuLook.GOOD if wearing else MenuLook.SUN, MenuLook.INK, MenuLook.TEXT)
	pill.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	if on == null:
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		inside.add_child(title)
		var note := MenuLook.ink("Note", "Some pieces are missing." if words.is_empty() else "There's room here!", MenuLook.TEXT, MenuLook.INK_SOFT)
		note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		inside.add_child(note)
		inside.add_child(pill)
		pill.visible = not words.is_empty()
	else:
		var head := HBoxContainer.new()
		head.mouse_filter = Control.MOUSE_FILTER_IGNORE
		inside.add_child(head)
		title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		head.add_child(title)
		head.add_child(pill)
		inside.add_theme_constant_override("separation", 14)
		# Without a hoodie or jacket the shop's first picture there would show a second shirt.
		inside.add_child(_pictures(on, ["hat", "top", "shirt"] if on.has("top") else ["hat", "shirt"]))
		inside.add_child(_pictures(on, ["trousers", "shoes", "pack"]))


func _pictures(on: Dictionary, slots: Array) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	for slot: String in slots:
		var picture := TextureRect.new()
		picture.name = slot
		picture.texture = ClothesTile.picture_of(slot, on.get(slot, ""))
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(picture)
	return row


func _link() -> void:
	for i: int in cards.size():
		var right: Button = replace[i] if replace[i].visible else cards[i]
		for b: Button in [cards[i], replace[i]]:
			b.focus_neighbor_left = b.get_path_to(cards[i] if b == replace[i] else _back)
			b.focus_neighbor_right = b.get_path_to(right)
			b.focus_neighbor_top = b.get_path_to(cards[i - 1] if i > 0 else _tab)
			b.focus_neighbor_bottom = b.get_path_to(cards[mini(i + 1, cards.size() - 1)])
	_tab.focus_neighbor_bottom = _tab.get_path_to(cards[0])
	_back.focus_neighbor_bottom = _back.get_path_to(cards[0])


func _ask(i: int) -> void:
	_asking = -1 if i == _asking else i
	_refresh()


func cancel() -> bool:
	if _asking < 0:
		return false
	_ask(_asking)
	return true


func _pick(i: int) -> void:
	var clothes: Wardrobe = _party.clothes
	var keep: bool = not clothes.kept(i + 1) or _asking == i
	_asking = -1
	var ok: bool = Wardrobe.keep_outfit(_party, i + 1) if keep else Wardrobe.wear_outfit(_party, i + 1)
	_refresh()
	if not ok:
		_heading.text = "Could not save. Try again." if keep or clothes.outfit(i + 1) != null else "Try another outfit."
		MenuLook.sound(self, "no")
		return
	MenuLook.sound(self, "badge")
	changed.emit()
