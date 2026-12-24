class_name FakeHomeServer
extends Node
## A stand-in for a home server that takes drawings, for tests only: it listens on 127.0.0.1 and answers GET
## /health and POST /drawings the way the real one does, with its checks and its daily cap. It keeps every
## drawing it accepts in `received` (never on disk), so a test can compare it with what the real server expects.
## It never talks to the real server.

const APP_ID: String = "titan-tamers-home"
const API_VERSION: int = 2
## The real server's limits.
const MAX_PHOTO_BYTES: int = 10 * 1024 * 1024
const MAX_FORM_BYTES: int = 64 * 1024
## Where nobody ever answers: the address of a server that is away. (The port of a stopped one is free again, and
## another test running on this computer may be given it.)
const AWAY: String = "http://127.0.0.1:1"

var daily_cap: int = 5
var used_today: int = 0
## Every request seen: {method, path, headers (lower-case names), body (String)}.
var requests: Array[Dictionary] = []
## Every drawing kept: {id, photo (bytes), mime, form, raw (the parsed request object)}.
var received: Array[Dictionary] = []
## When set, the next POST /drawings is read but answered with this status and no body (a server
## error), so a test can see a drawing stay waiting.
var fail_next_with: int = 0
## When set, every request is answered with a redirect to this address (a server that is not ours).
var redirect_to: String = ""
var _server: TCPServer
var _clients: Array[Dictionary] = []
var _next: int = 0


## Starts listening on a port of 127.0.0.1 that the computer picks (another one each time, so tests running side by
## side do not meet). Returns the base URL, or "" on failure.
func start() -> String:
	_server = TCPServer.new()
	if _server.listen(0, "127.0.0.1") == OK:
		return "http://127.0.0.1:%d" % _server.get_local_port()
	push_error("FakeHomeServer: no free port")
	return ""


## Stops listening and drops open connections. A test that goes on without a server uses AWAY.
func stop() -> void:
	if _server != null:
		_server.stop()
	for c: Dictionary in _clients:
		(c["peer"] as StreamPeerTCP).disconnect_from_host()
	_clients.clear()


func _exit_tree() -> void:
	stop()


func _process(_delta: float) -> void:
	if _server == null or not _server.is_listening():
		return
	while _server.is_connection_available():
		_clients.append({"peer": _server.take_connection(), "data": PackedByteArray()})
	for c: Dictionary in _clients.duplicate():
		var peer: StreamPeerTCP = c["peer"]
		peer.poll()
		if peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
			_clients.erase(c)
			continue
		var available: int = peer.get_available_bytes()
		if available > 0:
			var got: Array = peer.get_data(available)
			c["data"] = (c["data"] as PackedByteArray) + (got[1] as PackedByteArray)
		var request: Dictionary = _parse(c["data"])
		if not request.is_empty():
			_clients.erase(c)
			requests.append(request)
			_answer(peer, request)


## A full request {method, path, headers, body} once all of it has arrived, else {}.
func _parse(data: PackedByteArray) -> Dictionary:
	var end: int = -1
	for i: int in range(0, data.size() - 3):
		if data[i] == 13 and data[i + 1] == 10 and data[i + 2] == 13 and data[i + 3] == 10:
			end = i
			break
	if end < 0:
		return {}
	var lines: PackedStringArray = data.slice(0, end).get_string_from_utf8().split("\r\n")
	var first: PackedStringArray = lines[0].split(" ")
	var headers: Dictionary[String, String] = {}
	for line: String in lines.slice(1):
		var colon: int = line.find(":")
		if colon > 0:
			headers[line.left(colon).strip_edges().to_lower()] = line.substr(colon + 1).strip_edges()
	var length: int = int(headers.get("content-length", "0"))
	if data.size() < end + 4 + length:
		return {}
	var body: String = data.slice(end + 4, end + 4 + length).get_string_from_utf8()
	return {"method": first[0], "path": first[1] if first.size() > 1 else "", "headers": headers, "body": body}


func _answer(peer: StreamPeerTCP, request: Dictionary) -> void:
	var headers: Dictionary[String, String] = request["headers"]
	if not redirect_to.is_empty():
		_reply(peer, 302, {}, "Location: " + redirect_to + "\r\n")
	elif not _is_allowed_host(headers.get("host", "")):
		_reply(peer, 421, {"error": "wrong-host"})
	elif request["path"] == "/health" and request["method"] == "GET":
		_reply(peer, 200, {"ok": true, "app": APP_ID, "api": API_VERSION, "dailyCap": daily_cap,
			"remainingToday": maxi(0, daily_cap - used_today)})
	elif request["path"] == "/drawings" and request["method"] == "POST":
		_answer_drawing(peer, request)
	else:
		_reply(peer, 404, {"error": "not-found"})


## Answers a sent drawing as the real server does, step for step.
func _answer_drawing(peer: StreamPeerTCP, request: Dictionary) -> void:
	var headers: Dictionary[String, String] = request["headers"]
	if headers.get("content-type", "").split(";")[0].strip_edges().to_lower() != "application/json":
		_reply(peer, 415, {"error": "not-json"})
		return
	if used_today >= daily_cap:
		_reply(peer, 429, {"error": "daily-limit", "remainingToday": 0})
		return
	if fail_next_with != 0:
		_reply(peer, fail_next_with, {})
		fail_next_with = 0
		return
	var body: Variant = DrawingRules.parse_json(str(request["body"]))
	var checked: Dictionary = validate(body)
	if checked.has("error"):
		_reply(peer, int(checked["status"]), {"error": checked["error"]})
		return
	used_today += 1
	_next += 1
	var id: String = "20261128-120000-%06x" % _next
	checked["id"] = id
	checked["raw"] = body
	received.append(checked)
	_reply(peer, 201, {"ok": true, "id": id, "message": "Sent!", "remainingToday": maxi(0, daily_cap - used_today)})


## The real server's check of a drawing: {photo, mime, form} or {status, error}.
static func validate(body: Variant) -> Dictionary:
	var bad: Dictionary = {"status": 400, "error": "bad-request"}
	if not body is Dictionary:
		return bad
	var photo: Variant = (body as Dictionary).get("photo")
	var form: Variant = (body as Dictionary).get("form")
	if not photo is String or not form is Dictionary:
		return bad
	var p: String = photo
	var comma: int = p.find(",")
	if not p.begins_with("data:") or comma < 0:
		return bad
	var params: PackedStringArray = p.substr(5, comma - 5).split(";")
	if params.size() < 2 or params[params.size() - 1].to_lower() != "base64":
		return bad
	var mime: String = params[0].strip_edges().to_lower()
	if not mime in ["image/jpeg", "image/png", "image/webp"]:
		return {"status": 415, "error": "not-an-image"}
	var payload: String = p.substr(comma + 1)
	if payload.is_empty() or payload.length() % 4 != 0 or RegEx.create_from_string("^[A-Za-z0-9+/]*={0,2}$").search(payload) == null:
		return bad
	var bytes: PackedByteArray = Marshalls.base64_to_raw(payload)
	if bytes.is_empty():
		return bad
	if bytes.size() > MAX_PHOTO_BYTES:
		return {"status": 413, "error": "too-big"}
	if mime == "image/jpeg" and not PhotoPrep.is_jpeg(bytes):
		return {"status": 415, "error": "not-an-image"}
	if JSON.stringify(form).to_utf8_buffer().size() > MAX_FORM_BYTES:
		return {"status": 413, "error": "too-big"}
	return {"photo": bytes, "mime": mime, "form": form}


## The hosts the real server allows: 127.0.0.1, localhost, [::1] or a *.example name, any port.
static func _is_allowed_host(host: String) -> bool:
	var name: String = host.strip_edges().to_lower()
	var m: RegExMatch = RegEx.create_from_string("^([^:]+)(?::\\d{1,5})?$").search(name)
	if m == null:
		return name == "[::1]" or name.begins_with("[::1]:")
	var n: String = m.get_string(1)
	return n == "127.0.0.1" or n == "localhost" or (n.ends_with(".example") and n.length() > 8)


func _reply(peer: StreamPeerTCP, status: int, body: Dictionary, extra_headers: String = "") -> void:
	var text: String = JSON.stringify(body) if not body.is_empty() else ""
	var bytes: PackedByteArray = text.to_utf8_buffer()
	var head: String = "HTTP/1.1 %d X\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: %d\r\n%sConnection: close\r\n\r\n" % [status, bytes.size(), extra_headers]
	peer.put_data(head.to_utf8_buffer() + bytes)
	peer.disconnect_from_host()
