extends GameTest
## Hearts belong to a fighter, including through a change of places, a stay at the daycare and a second copy's save.

var file: String
var titans: GameTitans
var save: GameSave


func run() -> void:
	file = "user://tests/%s/friendship.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	titans = GameTitans.of(root)
	save = GameSave.of(root)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	old_team()
	fights_and_care()
	name_in_a_fight()
	at_daycare()
	two_copies()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func open() -> Party:
	save.use_file(file)
	return Party.open(save, titans)


func old_team() -> void:
	clear()
	var out := FileAccess.open(file, FileAccess.WRITE)
	var old: String = '{"version":1,"titans":[],"fighters":[{"uid":"a","id":"bubbo","level":32,"later":true},{"uid":"b","id":"zaplet","level":40}]}'
	out.store_string(old)
	out.close()
	var p := open()
	check(p.fighters[0].hearts() == 3 and p.fighters[1].hearts() == 0, "only the old lead gets a head start")
	check(not p.fighters[0].new_heart and FileAccess.get_file_as_string(file) == old, "no news or writes on opening")
	check(p.swap(0, 1) and p.persist() == OK, "change the lead")
	p = open()
	check(p.fighters[0].hearts() == 0 and p.fighters[1].hearts() == 3, "zero is remembered too")
	check(p.fighters[1].extra.get("later") == true, "a field we do not know stays")
	for bad: Variant in [-30, "lots", null, false]:
		check(Fighter.from_dict(titans, {"id": "bubbo", "friendship": bad}).hearts() == 0, "bad points start at zero")
	check(Fighter.from_dict(titans, {"id": "bubbo", "friendship": 9000}).hearts() == 5, "no more than five")


func fights_and_care() -> void:
	clear()
	var p := open()
	var f: Fighter = p.fighters[0]
	var other := Fighter.make(titans, "bubbo", 3)
	p.fighters.append(other)
	check(f.hearts() == 0 and not f.new_heart, "a fresh game")
	p.add_item("potion", 2)
	check(p.use_item("potion", 0).is_empty() and f.friendship == 0, "already well")
	f.take(3)
	p.use_item("potion", 0)
	check(f.friendship == Fighter.HEALED, "a potion for this one")
	other.take(1)
	p.visit_healer()
	check(other.friendship == Fighter.HEALED and f.friendship == Fighter.HEALED, "only the hurt one at the healer")
	var b := Battle.start(p, [Fighter.make(titans, "vinelet", 2)], false, 1)
	f.take(3)
	check(b.use_item("potion", 0) and f.friendship == 2 * Fighter.HEALED, "a potion in a fight")
	b.run_away()
	check(f.friendship == 2 * Fighter.HEALED, "no win for leaving")
	b = Battle.start(p, [Fighter.make(titans, "vinelet", 1)], true, 1)
	b.foe().take(b.foe().max_hp() - 1)
	b.play(0)
	check(b.outcome == "badge" and f.friendship == 2 * Fighter.HEALED + Fighter.WON, "one win")
	check(other.friendship == Fighter.HEALED, "no win on the bench")
	var stats: Array = [f.max_hp(), f.attack(), f.defence(), f.xp, f.level]
	check(f.befriend(5000) and f.hearts() == 5, "five full hearts")
	f.take(999)
	p.heal_all()
	check(not f.befriend(-5000) and f.hearts() == 5, "a rest takes nothing away")
	check(stats == [f.max_hp(), f.attack(), f.defence(), f.xp, f.level], "no fight advantage")
	check(p.persist() == OK and open().fighters[0].hearts() == 5, "kept after a restart")


func at_daycare() -> void:
	var p := open()
	var guest: Fighter = p.fighters[1]
	guest.friendship = Fighter.PER_HEART - Daycare.WIN_XP
	check(Daycare.bring(p, guest.uid) == "", "a stay")
	p.daycare.won_fight(p)
	check(p.persist() == OK, "the stay is saved")
	p = open()
	var home := Daycare.pick_up(p, guest.uid)
	check(home.problem.is_empty() and home.fighter.friendship == Fighter.PER_HEART, "training counts once on coming home")
	check(open().fighters[1].hearts() == 1, "that heart stays")


func name_in_a_fight() -> void:
	var p := open()
	var f: Fighter = p.fighters[0]
	f.nickname = "WWWWWWWWWWWW"
	var plate := FightHud.Plate.new(false)
	root.add_child(plate)
	plate.show_fighter(f, "")
	plate.show_words(f.title(), 50, f.hp(), f.max_hp())
	check(plate.friend.visible and plate.friend.get_rect().end.x < plate.level.position.x, "even a long name leaves room for the heart")
	check(plate.title.get_theme_font_size("font_size") >= 23, "letters stay tall")
	plate.show_fighter(p.fighters[1], "")
	check(not plate.friend.visible, "no heart on the next titan")
	plate.free()


func two_copies() -> void:
	var p := open()
	var other := GameSave.new()
	other.use_file(file)
	var there := Party.open(other, titans)
	there.fighters[1].befriend(600)
	check(there.persist() == OK, "another copy earns a heart")
	p.fighters[1].nickname = "Bubbles"
	check(p.persist() == OK and open().fighters[1].friendship == 1100, "a rename here cannot lose it")
	other.load_game()
	there = Party.open(other, titans)
	there.fighters[1].befriend(500)
	check(there.persist() == OK, "another walk there")
	check(Daycare.bring(p, p.fighters[1].uid) == "", "brought to daycare here")
	check(open().daycare.guests[0].fighter.friendship == 1600, "the heart came along to daycare")
	other.free()
