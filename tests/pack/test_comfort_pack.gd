extends PackTest
## A swipe, the flash as the pack opens, and the legendary card at the bottom of the pile.

var pulses: Array[float] = []


func run() -> void:
	var file: String = save_file("comfort-pack")
	use_save_with_coins(file)
	var audio: GameAudio = GameAudio.of(root)
	audio.use_settings_file(save_file("comfort-pack-settings"))
	var original: Callable = Rumble.vibrate
	Rumble.vibrate = func(_weak: float, _strong: float, seconds: float) -> void: pulses.append(seconds)
	for gentle: bool in [false, true]:
		audio.settings.gentle_effects = gentle
		audio.settings.rumble = not gentle
		pulses.clear()
		var screen: PackScreen = await open_pack_screen(LEGENDARY_PULL)
		await rip_by_swipe(screen)
		check(pulses.size() == int(audio.settings.rumble), "one roll at the rip when rumble is on")
		var peak: float = 0.0
		var end: int = Time.get_ticks_msec() + 5000
		while screen.stage == PackScreen.Stage.CHARGE and Time.get_ticks_msec() < end:
			peak = maxf(peak, screen.front_fx.flash)
			await process_frame
		check(screen.stage == PackScreen.Stage.REVEAL, "the cards are dealt")
		if screen.stage != PackScreen.Stage.REVEAL:
			break
		check(peak > 0.0 and peak <= 0.13 if gentle else peak == 1.0, "the pack stays in sight with gentle effects")
		for i: int in LEGENDARY_PULL.size():
			check(pulses.size() == int(audio.settings.rumble), "no thump before the legendary card")
			await uncover(screen)
		check(pulses.size() == (2 if audio.settings.rumble else 0), "a thump when it appears if rumble is on")
		await wait_seconds(0.2)
		var flash: float = screen.front_fx.flash
		check(flash > 0.0 and flash <= 0.13 if gentle else flash > 0.2, "the card's flash follows the setting too")
	Rumble.vibrate = original
	clear_save(file)
