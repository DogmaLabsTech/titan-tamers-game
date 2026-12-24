extends GameTest
## Sending drawings, against the fake home server on 127.0.0.1 (never the real one), with made-up
## pictures only:
## - a sent drawing arrives in the shape the home server expects (same fields, same
##   data: URL, same headers), and passes the real server's checks (the fake copies them);
## - the sent photo has no metadata (a made-up photo with GPS data loses it), and stays upright;
## - server away: the drawing waits and goes out later; the daily limit keeps it for tomorrow;
## - a refused drawing and a lost photo go stuck; a server error keeps it waiting;
## - the waiting list survives a restart and a damaged file.

## The request body and form fields the home server expects.
const BODY_KEYS: PackedStringArray = ["form", "photo"]
const FORM_KEYS: PackedStringArray = ["body", "bodyLabel", "createdAt", "drawingId", "moves", "name", "size", "sizeLabel", "type"]
const SECRET: String = "zorblax-secret-place"

var server: FakeHomeServer
var sender: DrawingSender
var folder: String


func run() -> void:
	folder = "user://test-upload-%d/" % randi()
	server = FakeHomeServer.new()
	root.add_child(server)
	sender = DrawingSender.new(DrawingQueue.new(folder))
	root.add_child(sender)
	sender.client.base_url = server.start()
	await sent_drawing_has_the_right_shape()
	check_photo_metadata_is_gone()
	check_sideways_photo_is_turned_upright()
	check_huge_picture_is_refused()
	await away_then_back()
	await one_long_frame_keeps_the_server()
	await a_silent_server_is_given_up()
	await daily_limit_keeps_it_for_tomorrow()
	await daily_limit_reply_keeps_it_waiting()
	await refused_lost_and_server_error()
	check_list_survives_restart_and_damage()
	check_only_safe_addresses()
	check_form_rules()
	await redirect_is_not_followed()
	await failed_save_stops_the_pass()
	await chained_passes_add_up()
	check_size_guards()
	check_damaged_list_that_cannot_move()
	await snap_after_stop_is_quiet()
	check_camera_is_turned()
	check_outside_change_is_merged()
	check_merge_keeps_the_final_status()
	check_merge_keeps_unknown_fields()
	check_failed_add_removes_only_its_own()
	await unreadable_photo_does_not_block()
	await read_tries_start_over_after_a_good_read()
	check_server_name_is_only_a_label()
	await asked_again_is_forgotten()
	check_script_runs_stay_away()
	server.stop()
	_remove_folder(folder)


func queue() -> DrawingQueue:
	return sender.queue


func zorblax_form(name: String = "Zorblax") -> Dictionary:
	return DrawingRules.make_form(name, "storm", "serpent", "big", ["Zap Zap", "", "  Big   Roar  "])


## A made-up picture: two colour blocks, so turning it can be seen.
func made_up_image(w: int, h: int) -> Image:
	var img := Image.create_empty(w, h, false, Image.FORMAT_RGB8)
	img.fill(Color(0.9, 0.2, 0.2))
	img.fill_rect(Rect2i(0, 0, w / 2, h), Color(0.2, 0.3, 0.9))
	return img


## A made-up camera photo: a JPEG with EXIF holding a GPS place (latitude ref and a GPS note with
## SECRET in it), the orientation tag, a comment and an XMP block, as tablets write them.
func photo_with_gps(w: int, h: int, orientation: int = 1) -> PackedByteArray:
	var jpeg: PackedByteArray = made_up_image(w, h).save_jpg_to_buffer(0.9)
	var tiff := PackedByteArray()
	tiff.append_array("MM".to_ascii_buffer())
	tiff.append_array(_be16(42))
	tiff.append_array(_be32(8))
	# IFD0 at 8: 2 entries (Orientation, GPS IFD pointer), then next-IFD 0
	tiff.append_array(_be16(2))
	tiff.append_array(_be16(0x0112) + _be16(3) + _be32(1) + _be16(orientation) + _be16(0))
	var gps_at: int = 8 + 2 + 2 * 12 + 4
	tiff.append_array(_be16(0x8825) + _be16(4) + _be32(1) + _be32(gps_at))
	tiff.append_array(_be32(0))
	# GPS IFD: LatitudeRef "N" and a GPSAreaInformation-like ASCII note holding SECRET
	var note: PackedByteArray = SECRET.to_ascii_buffer() + PackedByteArray([0])
	var note_at: int = gps_at + 2 + 2 * 12 + 4
	tiff.append_array(_be16(2))
	tiff.append_array(_be16(0x0001) + _be16(2) + _be32(2) + "N".to_ascii_buffer() + PackedByteArray([0, 0, 0]))
	tiff.append_array(_be16(0x001c) + _be16(2) + _be32(note.size()) + _be32(note_at))
	tiff.append_array(_be32(0))
	tiff.append_array(note)
	var exif: PackedByteArray = "Exif".to_ascii_buffer() + PackedByteArray([0, 0]) + tiff
	var xmp: PackedByteArray = "http://ns.adobe.com/xap/1.0/".to_ascii_buffer() + PackedByteArray([0]) + ("<x:xmpmeta>" + SECRET + "</x:xmpmeta>").to_ascii_buffer()
	var comment: PackedByteArray = (SECRET + " comment").to_ascii_buffer()
	var out: PackedByteArray = jpeg.slice(0, 2)
	out.append_array(_segment(0xe1, exif))
	out.append_array(_segment(0xe1, xmp))
	out.append_array(_segment(0xfe, comment))
	out.append_array(jpeg.slice(2))
	return out


func _segment(marker: int, content: PackedByteArray) -> PackedByteArray:
	return PackedByteArray([0xff, marker]) + _be16(content.size() + 2) + content


func _be16(v: int) -> PackedByteArray:
	return PackedByteArray([(v >> 8) & 0xff, v & 0xff])


func _be32(v: int) -> PackedByteArray:
	return PackedByteArray([(v >> 24) & 0xff, (v >> 16) & 0xff, (v >> 8) & 0xff, v & 0xff])


## The markers of a JPEG's header segments (up to the picture data).
func header_markers(jpeg: PackedByteArray) -> Array[int]:
	var markers: Array[int] = []
	var at: int = 2
	while at + 4 <= jpeg.size() and jpeg[at] == 0xff and jpeg[at + 1] != 0xda:
		markers.append(jpeg[at + 1])
		at += 2 + ((jpeg[at + 2] << 8) | jpeg[at + 3])
	return markers


## True when the bytes of `needle` appear anywhere in `haystack`.
func has_bytes(haystack: PackedByteArray, needle: String) -> bool:
	var n: PackedByteArray = needle.to_utf8_buffer()
	var at: int = haystack.find(n[0])
	while at >= 0 and at + n.size() <= haystack.size():
		if haystack.slice(at, at + n.size()) == n:
			return true
		at = haystack.find(n[0], at + 1)
	return false


func sent_drawing_has_the_right_shape() -> void:
	var original: PackedByteArray = photo_with_gps(2400, 1800)
	check(has_bytes(original, SECRET) and has_bytes(original, "Exif"), "the made-up photo really has GPS data")
	var jpeg: PackedByteArray = PhotoPrep.prepare(original)
	var id: String = queue().add(zorblax_form(), jpeg, 1764331503042)
	check(not id.is_empty(), "the drawing is kept")
	var summary: Dictionary = await sender.send_now()
	check(int(summary["sent"]) == 1, "one drawing went (got %s)" % summary)
	check(server.received.size() == 1, "the server got one drawing")
	if server.received.is_empty():
		return
	var got: Dictionary = server.received[0]
	var raw: Dictionary = got["raw"]
	var keys: Array = raw.keys()
	keys.sort()
	check(PackedStringArray(keys) == BODY_KEYS, "the body is {photo, form} as the home server expects (got %s)" % [keys])
	check(str(raw["photo"]).begins_with("data:image/jpeg;base64,"), "the photo is a JPEG data: URL")
	var form: Dictionary = got["form"]
	var form_keys: Array = form.keys()
	form_keys.sort()
	check(PackedStringArray(form_keys) == FORM_KEYS, "the form has the fields the home server expects (got %s)" % [form_keys])
	check(form["drawingId"] == id and form["name"] == "Zorblax" and form["type"] == "storm", "id, name and type go along")
	check(form["body"] == "serpent" and form["bodyLabel"] == "Slithers", "body and its label go along")
	check(form["size"] == "big" and form["sizeLabel"] == "Big", "size and its label go along")
	check(form["moves"] == ["Zap Zap", "Big Roar"], "empty moves dropped, spaces tidied (got %s)" % [form["moves"]])
	check(form["createdAt"] == "2025-11-28T12:05:03.042Z", "createdAt is an ISO time like toISOString (got %s)" % form["createdAt"])
	var post: Dictionary = server.requests.filter(func(r: Dictionary) -> bool: return r["path"] == "/drawings")[0]
	var headers: Dictionary = post["headers"]
	check(str(headers.get("content-type", "")).begins_with("application/json"), "sent as application/json")
	check(server.requests[0]["path"] == "/health", "it asks /health first")
	check(queue().find(id)["status"] == DrawingQueue.SENT and queue().find(id)["server_id"] == got["id"], "the drawing is marked sent with the server's id")
	check(not has_bytes(got["photo"], SECRET) and not has_bytes(got["photo"], "Exif"), "the photo the server got has no GPS data or EXIF")
	var img := Image.new()
	check(img.load_jpg_from_buffer(got["photo"]) == OK and img.get_size() == Vector2i(1600, 1200), "the server got a 1600 px JPEG (got %s)" % img.get_size())


func check_photo_metadata_is_gone() -> void:
	var out: PackedByteArray = PhotoPrep.prepare(photo_with_gps(800, 600))
	check(PhotoPrep.is_jpeg(out), "a photo with GPS data still comes out as a JPEG")
	check(not has_bytes(out, SECRET), "the GPS note, comment and XMP text are gone")
	check(not has_bytes(out, "Exif") and not has_bytes(out, "xmpmeta"), "no EXIF or XMP block is left")
	for marker: int in header_markers(out):
		check(marker == 0xe0 or (marker < 0xe1 or marker > 0xef) and marker != 0xfe, "no metadata segment left (found 0x%x)" % marker)
	# PNG text chunks too
	var png: PackedByteArray = made_up_image(300, 200).save_png_to_buffer()
	var chunk: PackedByteArray = "tEXtComment".to_ascii_buffer() + PackedByteArray([0]) + SECRET.to_ascii_buffer()
	var with_text: PackedByteArray = png.slice(0, 33) + _be32(chunk.size() - 4) + chunk + _be32(0) + png.slice(33)
	var from_png: PackedByteArray = PhotoPrep.prepare(with_text)
	check(PhotoPrep.is_jpeg(from_png) and not has_bytes(from_png, SECRET), "a PNG's text is gone too")
	check(PhotoPrep.prepare("not a picture".to_utf8_buffer()).is_empty(), "something that is not a picture is refused")


func check_sideways_photo_is_turned_upright() -> void:
	var out: PackedByteArray = PhotoPrep.prepare(photo_with_gps(400, 300, 6))
	var img := Image.new()
	img.load_jpg_from_buffer(out)
	check(img.get_size() == Vector2i(300, 400), "a photo taken sideways (orientation 6) is turned upright (got %s)" % img.get_size())
	check(PhotoPrep.fit_size(4000, 3000) == Vector2i(1600, 1200) and PhotoPrep.fit_size(800, 600) == Vector2i(800, 600), "only big photos shrink, to 1600 px")


func check_huge_picture_is_refused() -> void:
	var png: PackedByteArray = made_up_image(16, 16).save_png_to_buffer()
	# IHDR width (big-endian) set to 20480 px; decoding would fail on the checksum anyway, so the
	# header check is what refuses it
	png[16] = 0
	png[17] = 0
	png[18] = 0x50
	png[19] = 0
	check(PhotoPrep.declared_size(png).x == 20480, "the header size is read before decoding")
	check(PhotoPrep.prepare(png).is_empty(), "a picture over 16384 px is refused before decoding")


func away_then_back() -> void:
	server.stop()
	sender.client.base_url = FakeHomeServer.AWAY
	var id: String = queue().add(zorblax_form("Away One"), PhotoPrep.prepare(made_up_image(64, 64).save_png_to_buffer()), 1764331600000)
	var summary: Dictionary = await sender.send_now()
	check(not summary["reachable"] and queue().find(id)["status"] == DrawingQueue.WAITING, "server away: the drawing waits")
	sender.client.base_url = server.start()
	summary = await sender.send_now()
	check(summary["reachable"] and queue().find(id)["status"] == DrawingQueue.SENT, "server back: the drawing goes out later")


## The game stands still longer than a request may take (a big place loads, a tablet wakes up) while the server's
## answer comes: the server is there all the same.
func one_long_frame_keeps_the_server() -> void:
	var result: Array = [null]
	var ask: Callable = func() -> void: result[0] = await sender.client.health(0.6)
	ask.call()
	OS.delay_msec(900)
	await until(func() -> bool: return result[0] != null)
	check(int((result[0] as Dictionary).get("api", 0)) == FakeHomeServer.API_VERSION, "one long frame does not make the server look away (%s)" % [result[0]])


## A server that takes the call and never answers is given up after the timeout; it is not waited for for ever.
func a_silent_server_is_given_up() -> void:
	var silent := TCPServer.new()
	silent.listen(0, "127.0.0.1")
	var client := HomeClient.new()
	root.add_child(client)
	client.base_url = "http://127.0.0.1:%d" % silent.get_local_port()
	var result: Array = [null]
	var ask: Callable = func() -> void: result[0] = await client.health(0.3)
	ask.call()
	await until(func() -> bool: return result[0] != null)
	check(result[0] == {}, "a silent server counts as away (%s)" % [result[0]])
	silent.stop()
	client.queue_free()


## Waits until `ready` says true, at most 30 seconds (by the clock: a count of frames is short on a fast computer).
func until(ready: Callable) -> void:
	var end: int = Time.get_ticks_msec() + 30000
	while not ready.call() and Time.get_ticks_msec() < end:
		await process_frame


func daily_limit_keeps_it_for_tomorrow() -> void:
	server.used_today = server.daily_cap - 1
	var first: String = queue().add(zorblax_form("Limit One"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764331700000)
	var second: String = queue().add(zorblax_form("Limit Two"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764331700001)
	var posts_before: int = _posts()
	var summary: Dictionary = await sender.send_now()
	check(queue().find(first)["status"] == DrawingQueue.SENT, "the oldest goes while one is left today")
	check(queue().find(second)["status"] == DrawingQueue.WAITING and int(summary["remaining_today"]) == 0, "the next one waits: today's are used up")
	check(_posts() == posts_before + 1, "nothing is sent past what the server says is left")
	server.used_today = 0 # tomorrow
	await sender.send_now()
	check(queue().find(second)["status"] == DrawingQueue.SENT, "tomorrow it goes")


## The server can still say "daily-limit" (429) when /health said one was left (another tablet
## sent one in between): the drawing keeps waiting, it is not refused.
func daily_limit_reply_keeps_it_waiting() -> void:
	server.used_today = 0
	var id: String = queue().add(zorblax_form("Late Limit"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764331800000)
	server.requests.clear()
	var pass_done: Array = [false]
	var run_pass: Callable = func() -> void:
		await sender.send_now()
		pass_done[0] = true
	run_pass.call()
	# Use up the day right after /health answers, before the drawing arrives.
	await until(func() -> bool: return server.requests.size() >= 1)
	server.used_today = server.daily_cap
	await until(func() -> bool: return pass_done[0])
	check(queue().find(id)["status"] == DrawingQueue.WAITING, "a daily-limit reply keeps the drawing waiting for tomorrow")
	check(HomeClient.read_drawing_reply(429, "") == {"kind": "daily-limit"}, "429 reads as daily-limit")
	server.used_today = 0
	await sender.send_now()
	check(queue().find(id)["status"] == DrawingQueue.SENT, "and it goes the next day")


func refused_lost_and_server_error() -> void:
	server.used_today = 0
	var flaky: String = queue().add(zorblax_form("Flaky"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764331900000)
	server.fail_next_with = 500
	await sender.send_now()
	check(queue().find(flaky)["status"] == DrawingQueue.WAITING, "a server error keeps the drawing waiting")
	await sender.send_now()
	check(queue().find(flaky)["status"] == DrawingQueue.SENT, "and it goes on the next try")
	var lost: String = queue().add(zorblax_form("Lost"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764332000000)
	DirAccess.remove_absolute(queue().photo_path(lost))
	await sender.send_now()
	check(queue().find(lost)["status"] == DrawingQueue.STUCK and queue().find(lost)["stuck_reason"] == DrawingQueue.PHOTO_MISSING, "a lost photo goes stuck")
	check(HomeClient.read_drawing_reply(400, '{"error":"bad-request"}') == {"kind": "refused", "error": "bad-request"}, "400 bad-request is a refusal")
	check(HomeClient.read_drawing_reply(400, '{"error":"too-big"}') == {"kind": "offline"}, "a refusal code with the wrong status is not trusted")
	check(HomeClient.read_drawing_reply(503, "<html>") == {"kind": "offline"}, "anything else waits")


func check_list_survives_restart_and_damage() -> void:
	var again := DrawingQueue.new(folder)
	check(again.load_list() == OK, "the list reads back")
	check(again.drawings.size() == queue().drawings.size(), "every drawing is still there after a restart (%d)" % again.drawings.size())
	for d: Dictionary in queue().drawings:
		check(again.find(d["id"]).get("status") == d["status"], "drawing %s keeps its status" % d["form"]["name"])
	var f: FileAccess = FileAccess.open(again.list_path(), FileAccess.WRITE)
	f.store_string("{ not json")
	f.close()
	var damaged := DrawingQueue.new(folder)
	check(damaged.load_list() == ERR_FILE_CORRUPT, "a damaged list is noticed")
	check(damaged.drawings.size() >= queue().drawings.size() - 1, "a damaged list loads from its backup (%d)" % damaged.drawings.size())
	check(damaged.save_list() == OK, "and the next save writes a good list")
	var bad := DrawingQueue.new(folder)
	bad._take({"drawings": [{"id": "../../evil", "created_at": 1.0, "status": "waiting", "form": zorblax_form()}, {"id": "ok-1", "created_at": 1.0, "status": "waiting", "form": {"name": ""}}]})
	check(bad.drawings.is_empty(), "records with a bad id or form are dropped")


func check_only_safe_addresses() -> void:
	check(HomeClient.is_allowed_url("https://zorblax.example:19443"), "a home server's HTTPS address is allowed")
	check(HomeClient.home_url().is_empty() and not HomeClient.is_allowed_url(HomeClient.home_url()), "the repository names no home server")
	check(HomeClient.is_allowed_url("http://127.0.0.1:47100"), "this computer is allowed (tests)")
	check(not HomeClient.is_allowed_url("http://zorblax.example:80"), "plain HTTP elsewhere is refused")
	check(not HomeClient.is_allowed_url("http://127.0.0.1:1@zorblax.example"), "a user@host trick is refused")
	check(not HomeClient.is_allowed_url("http://127.0.0.1.zorblax.example:80"), "a look-alike host is refused")
	check(not DrawingQueue.is_id("abc\n") and DrawingQueue.is_id("abc-123"), "an id with a line break is refused")


func check_form_rules() -> void:
	check(DrawingRules.make_form("   ", "fire", "blob", "small", []).is_empty(), "no name, no form")
	check(DrawingRules.make_form("Zorb", "lava", "blob", "small", []).is_empty(), "an unknown type, no form")
	check(DrawingRules.make_form("Zorblaxatronic", "fire", "blob", "small", []).get("name") == "Zorblaxatron", "names are cut to 12 letters")
	check(DrawingRules.make_form("Zorb", "fire", "blob", "small", ["a", "b", "c", "d"]).get("moves").size() == 3, "at most three moves")
	var rng := RandomNumberGenerator.new()
	check(DrawingRules.friendly_name(rng, "Zappy") != "Zappy", "Pick for me picks a new name")


func _posts() -> int:
	return server.requests.filter(func(r: Dictionary) -> bool: return r["path"] == "/drawings").size()


func _remove_folder(path: String) -> void:
	for sub: String in DirAccess.get_directories_at(path):
		_remove_folder(path + sub + "/")
	for file: String in DirAccess.get_files_at(path):
		DirAccess.remove_absolute(path + file)
	DirAccess.remove_absolute(path)



## A server that answers with a redirect is not followed: only the one request is made, and the
## drawing waits.
func redirect_is_not_followed() -> void:
	server.used_today = 0
	queue().load_list() # the list was replaced by the damage test above
	var id: String = queue().add(zorblax_form("Bounce"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764340000000)
	var elsewhere := FakeHomeServer.new()
	root.add_child(elsewhere)
	server.redirect_to = elsewhere.start() + "/drawings"
	var summary: Dictionary = await sender.send_now()
	server.redirect_to = ""
	check(not summary["reachable"] and queue().find(id)["status"] == DrawingQueue.WAITING, "a redirect reads as away; the drawing waits")
	check(elsewhere.requests.is_empty(), "nothing goes to the address a redirect points at (got %d requests)" % elsewhere.requests.size())
	elsewhere.stop()
	elsewhere.queue_free()
	await sender.send_now()
	check(queue().find(id)["status"] == DrawingQueue.SENT, "the drawing goes once the server answers properly")


## When the list cannot be saved after a drawing went, the pass stops: no more go out unsaved.
func failed_save_stops_the_pass() -> void:
	server.used_today = 0
	var a: String = queue().add(zorblax_form("Unsaved A"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764341000000)
	var b: String = queue().add(zorblax_form("Unsaved B"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764341000001)
	# The list cannot be written: a folder sits where its temp file goes.
	var blocker: String = queue().list_path() + ".tmp"
	DirAccess.make_dir_absolute(blocker)
	var before: int = server.received.size()
	await sender.send_now()
	DirAccess.remove_absolute(blocker)
	check(server.received.size() == before + 1, "only one drawing goes while nothing can be saved (got %d)" % (server.received.size() - before))
	check(queue().find(b)["status"] == DrawingQueue.WAITING, "the next one waits")
	queue().load_list()
	check(queue().find(a)["status"] == DrawingQueue.WAITING, "(the list on disk still has the first waiting)")
	await sender.send_now()
	# What went before the failed save goes again: the server has no way to spot it.
	check(queue().find(a)["status"] == DrawingQueue.SENT and queue().find(b)["status"] == DrawingQueue.SENT, "after reading the list again both go")


## A second send_now while a pass runs adds a pass; the first caller's summary counts both.
func chained_passes_add_up() -> void:
	server.used_today = 0
	queue().add(zorblax_form("Chain A"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764342000000)
	var result: Array = [{}]
	var first: Callable = func() -> void: result[0] = await sender.send_now()
	first.call()
	queue().add(zorblax_form("Chain B"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764342000001)
	await sender.send_now()
	await until(func() -> bool: return not (result[0] as Dictionary).is_empty())
	check(int((result[0] as Dictionary).get("sent", 0)) == 2, "the summary counts both passes (got %s)" % result[0])


func check_size_guards() -> void:
	var png: PackedByteArray = made_up_image(16, 16).save_png_to_buffer()
	png[16] = 0
	png[17] = 0
	png[18] = 0x3e
	png[19] = 0x80 # 16000 wide
	png[20] = 0
	png[21] = 0
	png[22] = 0x3e
	png[23] = 0x80 # 16000 high: each edge fits, 256 MP does not
	check(not PhotoPrep.fits(PhotoPrep.declared_size(png)), "a picture with too many pixels is refused before decoding")
	var lossy: PackedByteArray = made_up_image(300, 200).save_webp_to_buffer(true, 0.8)
	var lossless: PackedByteArray = made_up_image(300, 200).save_webp_to_buffer(false)
	check(PhotoPrep.declared_size(lossy) == Vector2i(300, 200), "a lossy WebP's size is read first (got %s)" % PhotoPrep.declared_size(lossy))
	check(PhotoPrep.declared_size(lossless) == Vector2i(300, 200), "a lossless WebP's size is read first (got %s)" % PhotoPrep.declared_size(lossless))
	check(PhotoPrep.is_jpeg(PhotoPrep.prepare(lossy)), "a WebP still works")
	var jpeg: PackedByteArray = made_up_image(300, 200).save_jpg_to_buffer(0.9)
	var filled: PackedByteArray = jpeg.slice(0, 2) + PackedByteArray([0xff, 0xff]) + jpeg.slice(2)
	check(PhotoPrep.declared_size(filled) == Vector2i(300, 200), "fill bytes before a marker do not hide a JPEG's size")
	var no_frame: PackedByteArray = PackedByteArray([0xff, 0xd8, 0xff, 0xd9])
	check(PhotoPrep.prepare(no_frame).is_empty(), "a JPEG whose size cannot be read is refused")
	check(PhotoPrep.fits(Vector2i(8000, 6000)), "a 48 MP photo is still taken (and shrunk)")


## A damaged list that cannot be moved aside is replaced by the next save (not refused forever).
func check_damaged_list_that_cannot_move() -> void:
	var dir: String = folder + "stuck/"
	DirAccess.make_dir_recursive_absolute(dir)
	var q := DrawingQueue.new(dir)
	q.add(zorblax_form("Keeper"), PhotoPrep.prepare(made_up_image(32, 32).save_png_to_buffer()), 1764343000000)
	q.save_list() # so a .bak exists
	var f: FileAccess = FileAccess.open(q.list_path(), FileAccess.WRITE)
	f.store_string("{ damaged")
	f.close()
	# A folder where the set-aside copy would go makes the move fail.
	var now: int = int(Time.get_unix_time_from_system())
	for t: int in range(now, now + 5):
		DirAccess.make_dir_recursive_absolute("%s.damaged-%d/x" % [q.list_path(), t])
	var again := DrawingQueue.new(dir)
	check(again.load_list() == ERR_FILE_CORRUPT and again.drawings.size() == 1, "the damaged list loads from its backup")
	check(again.save_list() == OK, "a damaged list that could not move is replaced by the next save")


## Stopping the camera while a snap waits for its frame gives no picture and no error.
func snap_after_stop_is_quiet() -> void:
	var cam := CameraSnap.new()
	root.add_child(cam)
	cam._viewport = SubViewport.new()
	cam.add_child(cam._viewport)
	var result: Array = [null]
	var snap_it: Callable = func() -> void: result[0] = await cam.snap()
	snap_it.call()
	cam.stop()
	# A hidden test screen draws nothing, so the frame the snap waits for is announced by hand.
	RenderingServer.frame_post_draw.emit()
	for i: int in 3:
		await process_frame
	check(result[0] is PackedByteArray and (result[0] as PackedByteArray).is_empty(), "a snap after stop gives no picture")
	cam.queue_free()


## The camera picture follows the camera's own transform (a tablet held the other way turns it a
## quarter), keeps the frames' shape, and a second start() makes no second view.
func check_camera_is_turned() -> void:
	var quarter := Transform2D(PI / 2.0, Vector2(1.0, 0.0))
	check(CameraSnap.view_size(Transform2D.IDENTITY, Vector2i(1920, 1080)) == Vector2i(1600, 900), "a 16:9 camera gives a 16:9 picture")
	check(CameraSnap.view_size(quarter, Vector2i(1920, 1080)) == Vector2i(900, 1600), "a quarter turn makes it upright (got %s)" % CameraSnap.view_size(quarter, Vector2i(1920, 1080)))
	var feed := CameraFeed.new()
	feed.feed_transform = quarter
	var cam := CameraSnap.new()
	root.add_child(cam)
	cam._feed = feed
	cam._build_view()
	var mat: ShaderMaterial = (cam._viewport.get_node("Picture") as CanvasItem).material as ShaderMaterial
	check(cam._viewport.size == Vector2i(1200, 1600), "before the first frame the view is turned too (got %s)" % cam._viewport.size)
	check(mat.get_shader_parameter("x_axis") == quarter.x and mat.get_shader_parameter("y_axis") == quarter.y and mat.get_shader_parameter("origin") == quarter.origin, "the picture is drawn through the camera's transform")
	check(cam.start() and cam.get_children().filter(func(n: Node) -> bool: return n is SubViewport).size() == 1, "a second start() keeps the one view")
	cam._feed = null
	cam.stop()
	cam.queue_free()


## Someone else wrote the list: its drawings are kept and saving goes on (not refused forever).
func check_outside_change_is_merged() -> void:
	var dir: String = folder + "merge/"
	var mine := DrawingQueue.new(dir)
	mine.load_list()
	mine.add(zorblax_form("Mine"), PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer()), 1764344000000)
	var other := DrawingQueue.new(dir)
	other.load_list()
	other.add(zorblax_form("Theirs"), PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer()), 1764344000001)
	var their_file: PackedByteArray = FileAccess.get_file_as_bytes(other.list_path())
	var id: String = mine.add(zorblax_form("Mine Too"), PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer()), 1764344000002)
	check(not id.is_empty(), "after someone else wrote the list, a new drawing is still kept")
	var after := DrawingQueue.new(dir)
	after.load_list()
	check(after.drawings.size() == 3, "and nobody's drawing is lost (got %d)" % after.drawings.size())
	check(FileAccess.get_file_as_bytes(mine.list_path() + ".bak") == their_file, "the backup holds the other writer's file")


## A drawing both lists have keeps the more final status: sent or stuck beats waiting.
func check_merge_keeps_the_final_status() -> void:
	var dir: String = folder + "merge-status/"
	var mine := DrawingQueue.new(dir)
	mine.load_list()
	var jpeg: PackedByteArray = PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer())
	var a: String = mine.add(zorblax_form("Both A"), jpeg, 1764346000000)
	var b: String = mine.add(zorblax_form("Both B"), jpeg, 1764346000001)
	var other := DrawingQueue.new(dir)
	other.load_list()
	other.record_outcome(a, DrawingQueue.SENT, "server-a", 1764346000500)
	mine.record_outcome(b, DrawingQueue.REFUSED) # this save merges: theirs has a sent, b waiting
	var after := DrawingQueue.new(dir)
	after.load_list()
	check(after.find(a)["status"] == DrawingQueue.SENT and after.find(a)["server_id"] == "server-a", "a drawing the other writer sent stays sent (got %s)" % after.find(a).get("status"))
	check(after.find(b)["status"] == DrawingQueue.STUCK, "a drawing this list marked stuck stays stuck")
	check(not after.find(a).has("stuck_reason") and not after.find(b).has("server_id"), "and no field of the other status is carried over")


## The merge keeps fields this version does not know (a newer game may write them), in records and
## at the top of the file.
func check_merge_keeps_unknown_fields() -> void:
	var dir: String = folder + "merge-fields/"
	var mine := DrawingQueue.new(dir)
	mine.load_list()
	var jpeg: PackedByteArray = PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer())
	var shared_id: String = mine.add(zorblax_form("Shared"), jpeg, 1764347000000)
	var text: String = FileAccess.get_file_as_string(mine.list_path())
	var data: Dictionary = DrawingRules.parse_json(text)
	data["album"] = "blue"
	(data["drawings"][0] as Dictionary)["sticker"] = "star"
	var theirs: Dictionary = (data["drawings"][0] as Dictionary).duplicate(true)
	theirs["id"] = "their-only-1"
	theirs["created_at"] = 1764347000001
	theirs["sticker"] = "moon"
	(data["drawings"] as Array).append(theirs)
	var f: FileAccess = FileAccess.open(mine.list_path(), FileAccess.WRITE)
	f.store_string(JSON.stringify(data))
	f.close()
	mine.add(zorblax_form("Later"), jpeg, 1764347000002)
	var saved: Dictionary = DrawingRules.parse_json(FileAccess.get_file_as_string(mine.list_path()))
	var by_id: Dictionary = {}
	for rec: Dictionary in saved["drawings"]:
		by_id[rec["id"]] = rec
	check(saved.get("album") == "blue", "a field at the top of the other writer's file is kept")
	check(by_id.get(shared_id, {}).get("sticker") == "star", "a field the other writer added to a shared drawing is kept")
	check(by_id.get("their-only-1", {}).get("sticker") == "moon", "a field on the other writer's own drawing is kept")
	var again := DrawingQueue.new(dir)
	again.load_list()
	again.add(zorblax_form("Even Later"), jpeg, 1764347000003)
	var resaved: Dictionary = DrawingRules.parse_json(FileAccess.get_file_as_string(mine.list_path()))
	check(resaved.get("album") == "blue" and (resaved["drawings"][0] as Dictionary).get("sticker") == "star", "and a plain load and save keeps them too")


## When saving a new drawing fails after a merge, only that drawing is taken back out.
func check_failed_add_removes_only_its_own() -> void:
	var dir: String = folder + "merge-rollback/"
	var mine := DrawingQueue.new(dir)
	mine.load_list()
	var jpeg: PackedByteArray = PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer())
	mine.add(zorblax_form("First"), jpeg, 1764348000000)
	var other := DrawingQueue.new(dir)
	other.load_list()
	var theirs: String = other.add(zorblax_form("Theirs Late"), jpeg, 1764348009999) # sorts after the new one
	var blocker: String = mine.list_path() + ".tmp"
	DirAccess.make_dir_absolute(blocker)
	var failed: String = mine.add(zorblax_form("Not Kept"), jpeg, 1764348000001, "not-kept-1")
	DirAccess.remove_absolute(blocker)
	check(failed.is_empty(), "(the save failed)")
	check(mine.find("not-kept-1").is_empty(), "the drawing that could not be saved is taken out")
	check(not mine.find(theirs).is_empty(), "and the other writer's drawing merged in stays (got %d drawings)" % mine.drawings.size())


## A photo that cannot be read keeps its drawing waiting, but the ones behind it still go; after
## a few passes in a row it counts as lost.
func unreadable_photo_does_not_block() -> void:
	server.used_today = 0
	queue().load_list()
	var bad: String = queue().add(zorblax_form("Unreadable"), PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer()), 1764345000000)
	var good: String = queue().add(zorblax_form("Behind It"), PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer()), 1764345000001)
	FileAccess.open(queue().photo_path(bad), FileAccess.WRITE).close() # now 0 bytes
	var clock: Array[int] = [1764345000000]
	sender.now_ms = func() -> int: return clock[0]
	await sender.send_now()
	check(queue().find(good)["status"] == DrawingQueue.SENT, "the drawing behind an unreadable photo still goes")
	check(queue().find(bad)["status"] == DrawingQueue.WAITING, "the unreadable one waits at first")
	for i: int in DrawingSender.READ_TRIES:
		clock[0] += 1000
		await sender.send_now()
	check(queue().find(bad)["status"] == DrawingQueue.WAITING, "quick passes alone never make it lost")
	clock[0] += DrawingSender.READ_GIVE_UP_MS
	await sender.send_now()
	check(queue().find(bad)["status"] == DrawingQueue.STUCK, "after %d passes and some minutes it counts as lost" % DrawingSender.READ_TRIES)
	sender.now_ms = func() -> int: return int(Time.get_unix_time_from_system() * 1000.0)


## A photo that reads fine once starts its count of failed reads over.
func read_tries_start_over_after_a_good_read() -> void:
	server.used_today = 0
	var clock: Array[int] = [1764349000000]
	sender.now_ms = func() -> int: return clock[0]
	var jpeg: PackedByteArray = PhotoPrep.prepare(made_up_image(16, 16).save_png_to_buffer())
	var id: String = queue().add(zorblax_form("Flaky"), jpeg, 1764349000000)
	FileAccess.open(queue().photo_path(id), FileAccess.WRITE).close()
	for i: int in DrawingSender.READ_TRIES - 1:
		await sender.send_now()
	# Readable once; the server is busy, so it still waits.
	var f: FileAccess = FileAccess.open(queue().photo_path(id), FileAccess.WRITE)
	f.store_buffer(jpeg)
	f.close()
	server.fail_next_with = 503
	await sender.send_now()
	check(queue().find(id)["status"] == DrawingQueue.WAITING, "(a busy server keeps it waiting)")
	FileAccess.open(queue().photo_path(id), FileAccess.WRITE).close()
	clock[0] += DrawingSender.READ_GIVE_UP_MS
	await sender.send_now()
	check(queue().find(id)["status"] == DrawingQueue.WAITING, "after a good read the count starts over, so one more failed read is not lost")
	f = FileAccess.open(queue().photo_path(id), FileAccess.WRITE)
	f.store_buffer(jpeg)
	f.close()
	await sender.send_now()
	check(queue().find(id)["status"] == DrawingQueue.SENT, "(and it goes once readable)")
	sender.now_ms = func() -> int: return int(Time.get_unix_time_from_system() * 1000.0)


func check_server_name_is_only_a_label() -> void:
	var q := DrawingQueue.new(folder + "label/")
	q._take({"drawings": [{"id": "abc-1", "created_at": 1.0, "status": "sent", "server_id": "2026_11.abc", "form": zorblax_form()}]})
	check(q.drawings.size() == 1, "a sent drawing keeps any short server name")


## A repeat pass asked for while leaving is not carried into the next send.
func asked_again_is_forgotten() -> void:
	sender._again = true
	server.requests.clear()
	await sender.send_now()
	var healths: int = server.requests.filter(func(r: Dictionary) -> bool: return r["path"] == "/health").size()
	check(healths == 1, "one send is one pass (got %d)" % healths)


## A test or tool that opens Upload without the test settings gets no server and a scratch folder.
func check_script_runs_stay_away() -> void:
	check(UploadScreen.run_as_script(), "(this runs as a script)")
	check(UploadScreen.default_url() == "" and not HomeClient.is_allowed_url(UploadScreen.default_url()), "a script run has no home server")
	check(UploadScreen.default_dir() != DrawingQueue.DEFAULT_DIR, "a script run never uses the real list")
	# The game itself (no --script; only a made-up command line, nothing is opened or called):
	var game_args: PackedStringArray = ["--path", "/made/up/game"]
	check(not UploadScreen.run_as_script(game_args), "the game is not a script run")
	check(UploadScreen.default_dir(game_args) == DrawingQueue.DEFAULT_DIR, "the game uses the real drawings folder")
	ProjectSettings.set_setting(HomeClient.HOME_SETTING, "https://zorblax.example:19443")
	check(UploadScreen.default_url(game_args) == "https://zorblax.example:19443", "the game sends to the address in the setting")
	ProjectSettings.set_setting(HomeClient.HOME_SETTING, null)
	check(UploadScreen.default_dir(["-s", "x.gd"]) != DrawingQueue.DEFAULT_DIR and UploadScreen.default_url(["-s", "x.gd"]) == "", "-s counts as a script run too")
