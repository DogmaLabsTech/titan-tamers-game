class_name LobbySession
extends Node
## The network side of the Multiplayer lobby, with no screen: one device hosts, up to three others
## join with the host's code (JoinCode), and everyone sees the same player list (name and team).
## Also sent: the test message ("hi"), and trades and friendly fights between two players (DealDesk
## messages: the host passes them on between joiners, and runs the fights with FightReferee).
##
## How it talks: Godot's ENet connection (UDP) straight between the devices, on the home Wi-Fi or the
## Tailscale network, no server in between. Each message is one small JSON object. Only the host listens, and
## only from host() until leave(). A joiner opens no port others can reach (its socket only answers
## the host it called). The host checks everything a joiner sends (size, kind, version, names, titan
## ids) and joiners check what the host sends, so a bad or old copy of the game cannot break another.

## The host let this device in (a joiner), or hosting started (the host).
signal joined
## The list of players changed (someone joined, left, or this device just got the list).
signal players_changed
## A player sent the test message. `what` is one of SAYINGS.
signal said(player_name: String, what: String)
## A trade or fight message from another player (`message["k"]` is one of DealDesk.KINDS).
signal got(from: int, message: Dictionary)
## A player left the lobby (every device hears it, the host from the connection, joiners from the list).
signal player_left(id: int)
## The session closed by itself. `reason` is the message to show the player (one of the texts below).
signal ended(reason: String)

## Messages are only understood by the same game.
const GAME_ID: String = "titan-tamers-v2"
## Raise this whenever what the devices send each other changes: a copy of the game with another
## number cannot join (the old one is told to update).
## 2: trades and friendly fights (the "to" and "from" messages).
const VERSION: int = 2
const PORT: int = 24816
const MAX_PLAYERS: int = 4
const MAX_NAME: int = 16
const MAX_TEAM: int = 6
const MAX_NICKNAME: int = 20
## A joiner's message bigger than this is not from a real copy of the game: the sender is dropped.
const MAX_PACKET: int = 4096
## The host's biggest message (the full lobby: 4 players, 6 titans each, long nicknames) stays well
## under this; a joiner ignores anything bigger.
const MAX_HOST_PACKET: int = 16384
## The only test messages there are. Nothing a player types is sent.
const SAYINGS: PackedStringArray = ["hi"]
## Seconds between two test messages from one player; more are dropped.
const SAY_GAP: float = 0.5
## More messages than this in one second from one device is not a real copy of the game: dropped.
const MAX_MESSAGES_PER_SECOND: int = 20
## Characters never kept in a name: invisible ones and ones that flip text direction.
const HIDDEN_CHARACTERS: Array[Vector2i] = [
	Vector2i(0x0300, 0x036F), Vector2i(0x1AB0, 0x1AFF), Vector2i(0x1DC0, 0x1DFF), Vector2i(0x200B, 0x200F),
	Vector2i(0x202A, 0x202E), Vector2i(0x2060, 0x206F), Vector2i(0x20D0, 0x20FF), Vector2i(0xFE00, 0xFE0F),
	Vector2i(0xFE20, 0xFE2F), Vector2i(0xFEFF, 0xFEFF), Vector2i(0x00AD, 0x00AD), Vector2i(0x061C, 0x061C),
	Vector2i(0x115F, 0x1160), Vector2i(0x180E, 0x180E), Vector2i(0x2028, 0x2029), Vector2i(0x2800, 0x2800),
	Vector2i(0x3164, 0x3164), Vector2i(0xFFA0, 0xFFA0), Vector2i(0xE0000, 0xE007F),
]
## Interfaces that are not a network friends are on: Docker and container bridges, virtual
## machines (a desktop may run some), and phone data on an iPad with a SIM (its 100.x address would
## look like Tailscale). Tailscale itself (tailscale0, utun on Apple devices) is kept.
const UNREACHABLE_INTERFACES: PackedStringArray = [
	"docker", "br-", "veth", "virbr", "vnet", "vmnet", "vboxnet", "lxc", "lxd", "podman", "cni", "pdp_ip", "rmnet", "lo",
]
## Seconds a leaving host keeps its connection open so its "bye" reaches the joiners (it refuses
## new joiners meanwhile). Godot drops a message that arrives together with the disconnect.
const BYE_GRACE: float = 0.3

const BAD_CODE: String = "That code doesn't look right. Type the number on the host's screen."
const NOT_FOUND: String = "No game found with that code. Check the number, and that both are on the same Wi-Fi."
const OLDER: String = "Your game is older than the host's. Update this game, then join again."
const NEWER: String = "The host's game is older than yours. Update the host's game, then join again."
const NOT_THIS_GAME: String = "That code is for something that isn't Titan Tamers."
const FULL: String = "That game is full (4 players)."
const HOST_LEFT: String = "The host left the game."
const LOST: String = "Lost the connection to the host's game."
const CANT_HOST: String = "Couldn't start a game here. Close any other copy of the game and try again."
const NO_NETWORK: String = "This device isn't on a Wi-Fi network. Join the Wi-Fi, then try again."

enum State { IDLE, HOSTING, JOINING, IN_LOBBY }

## Which address the host listens on: "*" for every network this device is on. Tests use 127.0.0.1.
var bind_address: String = "*"
var port: int = PORT
## The version this copy says it is (tests change it to play an old copy).
var version: int = VERSION
## True: this copy tells the others which titans it knows (knows_titan). Tests turn it off to play a copy from before that.
var tells_titans: bool = true
## Seconds a joiner waits for the host before saying NOT_FOUND.
var join_timeout: float = 6.0
## Seconds a new joiner has to say hello before the host drops it.
var hello_timeout: float = 3.0
## Milliseconds of silence before a lost device is dropped (ENet's own timeout, shortened).
var drop_after_ms: int = 8000

var state: State = State.IDLE
## This device's id in the session (1 is the host).
var my_id: int = 0
## Peer id -> {"name": String, "team": Array[{"id", "nickname"}], "host": bool, "seat": int}, everyone
## in the lobby. Seats count up in join order (peer ids are random), so every device lists the same order.
## And "titans": the ids of the titans that player's game knows, missing when it is a game from before it told (knows_titan).
var players: Dictionary[int, Dictionary] = {}

var _peer: ENetMultiplayerPeer
var _my_name: String = ""
var _my_team: Array = []
var _join_started: int = 0
## Host: peers that connected but have not said hello yet -> when they connected (msec).
var _waiting: Dictionary[int, int] = {}
## Host: peers that were refused -> when to drop them (msec), so the refusal reaches them first.
var _refused: Dictionary[int, int] = {}
## Host: peer id -> when it last said something (msec).
var _last_said: Dictionary[int, int] = {}
var _host_said_bye: bool = false
## Host: peer id -> [start of this second (msec), messages in it].
var _message_counts: Dictionary[int, Array] = {}
## Peers already named in a warning (one warning each, so a bad device cannot fill the log).
var _warned: Dictionary[int, bool] = {}
## A host connection that is still sending its "bye" (closed BYE_GRACE after Leave). Shared by
## every session, so hosting again from a new Multiplayer screen (after Back) can close it at once.
static var _leaving: ENetMultiplayerPeer
var _next_seat: int = 0
## A joiner's reason to end, noted during poll() and acted on after it (closing the connection
## inside its own poll crashes Godot).
var _end_after_poll: String = ""


## Starts hosting: listens for joiners. Returns "" on success, else the message to show.
func host(player_name: String, team: Array) -> String:
	leave()
	# Hosting again right after Leave: the old connection still holds the port, so close it now.
	_close_peer(_leaving)
	_leaving = null
	if codes().is_empty():
		return NO_NETWORK
	_peer = ENetMultiplayerPeer.new()
	_peer.set_bind_ip(bind_address)
	# One spare connection beyond the three joiners, so a fourth can be told the game is full.
	var err: Error = _peer.create_server(port, MAX_PLAYERS)
	if err != OK:
		push_warning("Multiplayer: could not host on port %d (%s)" % [port, error_string(err)])
		_peer = null
		return CANT_HOST
	_connect_peer_signals()
	state = State.HOSTING
	my_id = 1
	_my_name = clean_name(player_name)
	_my_team = clean_team(team)
	players = {1: {"name": _my_name, "team": _my_team, "host": true, "seat": 0}}
	if tells_titans:
		players[1]["titans"] = known_titans()
	_next_seat = 1
	joined.emit()
	players_changed.emit()
	return ""


## Joins the game behind `code`. Returns "" when it started looking (then joined or ended
## follows), else the message to show.
func join(code: String, player_name: String, team: Array) -> String:
	leave()
	var address: String = JoinCode.decode(code)
	if address.is_empty():
		return BAD_CODE
	_peer = ENetMultiplayerPeer.new()
	var err: Error = _peer.create_client(address, port)
	if err != OK:
		push_warning("Multiplayer: could not start joining (%s)" % error_string(err))
		_peer = null
		return NOT_FOUND
	_connect_peer_signals()
	state = State.JOINING
	_my_name = clean_name(player_name)
	_my_team = clean_team(team)
	_join_started = Time.get_ticks_msec()
	return ""


## Sends the test message to everyone in the lobby (and shows it here).
func say(what: String) -> void:
	if not what in SAYINGS or not is_in_lobby():
		return
	if state == State.HOSTING:
		_host_says(1, what)
	else:
		_send(1, {"t": "say", "what": what})


## This player's team changed (a trade): everyone's list shows the new one. (An older host leaves out the message, so
## there the list stays as it was: no reason to turn that copy away, so VERSION is the same.)
func change_team(team: Array) -> void:
	var fresh: Array = clean_team(team)
	if not is_in_lobby() or fresh == _my_team:
		return
	_my_team = fresh
	if state == State.HOSTING:
		_team_changed(1, fresh)
	else:
		_send(1, {"t": "team", "team": fresh})


## True when player `id`'s game has the titan with this look_id. An older game does not tell which titans it knows (no
## "titans" in its entry) and has no fused, no new and no dark one: a titan such a game cannot read is a
## message it drops without a word, and its player would wait for ever. (Older games leave the list out and skip it when
## they get it: no reason to turn them away, so VERSION is the same.)
func knows_titan(id: int, look_id: String) -> bool:
	var titans: GameTitans = _titans()
	var titan: GameTitans.Titan = titans.get_titan(look_id) if titans != null else null
	if titan == null:
		return false
	if id == my_id:
		return true
	var told: Variant = players.get(id, {}).get("titans")
	if told is Array:
		return titan.id in (told as Array)
	return not titan.dark and not titan.is_new and titan.fused_from.is_empty()


## The ids of all titans this game knows, the fused ones too.
static func known_titans() -> Array:
	var titans: GameTitans = _titans()
	if titans == null:
		return []
	return (titans.all() + titans.fusions()).map(func(t: GameTitans.Titan) -> String: return t.id)


## The titans another device says it knows, as far as this game knows them too (so the list never grows past this game's own).
## Null when it said nothing of the kind.
static func clean_known(raw: Variant) -> Variant:
	if not raw is Array:
		return null
	return known_titans().filter(func(id: String) -> bool: return id in (raw as Array))


func _team_changed(id: int, team: Array) -> void:
	players[id]["team"] = team
	_send_lobby()
	players_changed.emit()


## Leaves the lobby. A host tells the joiners it is leaving and stops listening. Ends nothing on
## screen (no `ended` signal): the player chose this.
func leave() -> void:
	if _peer == null:
		state = State.IDLE
		return
	if state == State.HOSTING:
		_send_to_players({"t": "bye"})
		_peer.refuse_new_connections = true
		_peer.host.flush()
		_leaving = _peer
		_peer = null
		_leaving.peer_connected.disconnect(_on_peer_connected)
		_leaving.peer_disconnected.disconnect(_on_peer_disconnected)
		_close_later(_leaving)
	_close()


## Keeps `peer` working for BYE_GRACE (so a lost "bye" is sent again), then closes it. Static and
## driven by the tree's frames, so it goes on after this node is gone (Back leaves the screen at
## once). The function holds the connection itself: a plain method reference would let it be freed,
## and closed, straight away. Whatever joiners still send is thrown away.
static func _close_later(peer: ENetMultiplayerPeer) -> void:
	var tree: SceneTree = Engine.get_main_loop() as SceneTree
	var deadline: int = Time.get_ticks_msec() + int(BYE_GRACE * 1000.0)
	var holder: Dictionary = {}
	holder["tick"] = func() -> void:
		if Time.get_ticks_msec() >= deadline or peer.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED:
			tree.process_frame.disconnect(holder["tick"])
			holder.clear()
			_close_peer(peer)
			return
		peer.poll()
		while peer.get_available_packet_count() > 0:
			peer.get_packet()
	tree.process_frame.connect(holder["tick"])


static func _close_peer(peer: ENetMultiplayerPeer) -> void:
	if peer != null and peer.get_connection_status() != MultiplayerPeer.CONNECTION_DISCONNECTED:
		peer.close()


func is_in_lobby() -> bool:
	return state == State.HOSTING or state == State.IN_LOBBY


## True while this device listens for joiners.
func is_listening() -> bool:
	return state == State.HOSTING


## The codes friends can join this device with, best first (home Wi-Fi before Tailscale).
func codes() -> PackedStringArray:
	if bind_address != "*":
		return codes_from([{"name": "test", "addresses": [bind_address]}], true)
	return codes_from(IP.get_local_interfaces())


## The codes for these network interfaces (as IP.get_local_interfaces() lists them), best first.
## Leaves out networks no friend can reach: virtual machines, Docker, phone data, and this computer
## itself (unless `allow_this_computer`).
static func codes_from(interfaces: Array, allow_this_computer: bool = false) -> PackedStringArray:
	var found: PackedStringArray = []
	for interface: Variant in interfaces:
		var interface_name: String = str((interface as Dictionary).get("name", ""))
		if _is_unreachable_interface(interface_name):
			continue
		for address: Variant in (interface as Dictionary).get("addresses", []):
			var code: String = JoinCode.encode(str(address))
			if not code.is_empty() and (allow_this_computer or not code.begins_with("9")) and not code in found:
				found.append(code)
	var by_preference: Callable = func(a: String, b: String) -> bool:
		return JoinCode.PREFERENCE.find(a.substr(0, 1)) < JoinCode.PREFERENCE.find(b.substr(0, 1))
	var sorted: Array = Array(found)
	sorted.sort_custom(by_preference)
	return PackedStringArray(sorted)


## The players in join order (the host first).
func player_list() -> Array[Dictionary]:
	var ids: Array[int] = players.keys()
	ids.sort_custom(func(a: int, b: int) -> bool: return int(players[a]["seat"]) < int(players[b]["seat"]))
	var list: Array[Dictionary] = []
	for id: int in ids:
		var entry: Dictionary = players[id].duplicate()
		entry["id"] = id
		entry["me"] = id == my_id
		list.append(entry)
	return list


static func _is_unreachable_interface(interface_name: String) -> bool:
	for prefix: String in UNREACHABLE_INTERFACES:
		if interface_name.begins_with(prefix):
			return true
	return false


## A player name fit to send and show: no control characters, at most MAX_NAME long, never empty.
## Brackets go too: the lobby adds "(host)" and "(you)" itself, so a name cannot pretend to be either.
static func clean_name(raw: Variant) -> String:
	var text: String = _printable(raw).replace("(", "").replace(")", "").strip_edges().left(MAX_NAME).strip_edges()
	return text if not text.is_empty() else "Player"


## A team fit to send: at most MAX_TEAM titans that exist in this game, each with a clean nickname.
## Takes GameSave titans or the dictionaries another device sent.
static func clean_team(raw: Variant) -> Array:
	var team: Array = []
	if not raw is Array:
		return team
	var titans: GameTitans = _titans()
	for item: Variant in raw:
		if team.size() >= MAX_TEAM:
			break
		var id: Variant = null
		var nickname: Variant = ""
		if item is GameSave.OwnedTitan:
			id = (item as GameSave.OwnedTitan).id
			nickname = (item as GameSave.OwnedTitan).nickname
		elif item is Dictionary:
			id = (item as Dictionary).get("id")
			nickname = (item as Dictionary).get("nickname", "")
		if id is String and titans != null and titans.get_titan(id) != null:
			team.append({"id": id, "nickname": clean_nickname(nickname)})
	return team


## A nickname as it may be shown: printable, trimmed, at most MAX_NICKNAME letters.
static func clean_nickname(raw: Variant) -> String:
	return _printable(raw).strip_edges().left(MAX_NICKNAME)


static func _printable(raw: Variant) -> String:
	if not raw is String:
		return ""
	var out: String = ""
	for i: int in (raw as String).length():
		var c: int = (raw as String).unicode_at(i)
		if _is_space(c):
			out += " "
		elif c >= 32 and c != 127 and not (c >= 0x80 and c < 0xA0) and not _is_hidden(c):
			out += char(c)
	return out


## Other kinds of space become a plain one, so a name of only spaces counts as empty.
static func _is_space(c: int) -> bool:
	return c == 0x00A0 or (c >= 0x2000 and c <= 0x200A) or c == 0x202F or c == 0x205F or c == 0x3000


static func _is_hidden(c: int) -> bool:
	for span: Vector2i in HIDDEN_CHARACTERS:
		if c >= span.x and c <= span.y:
			return true
	return false


## True for an address inside the home: one a join code can stand for (IPv4, also written as
## "::ffff:192.168.1.5"). The host drops a connection from anywhere else.
static func is_home_address(address: String) -> bool:
	return not JoinCode.encode(address.trim_prefix("::ffff:")).is_empty()


static func _titans() -> GameTitans:
	var loop: SceneTree = Engine.get_main_loop() as SceneTree
	if loop == null or not loop.root.has_node("/root/Titans"):
		return null
	return GameTitans.of(loop.root)


func _exit_tree() -> void:
	leave()


func _process(_delta: float) -> void:
	if _peer == null:
		return
	_peer.poll()
	# Messages that came before a disconnect still count (the host's "bye" before it closes).
	while _peer != null and _peer.get_available_packet_count() > 0:
		var from: int = _peer.get_packet_peer()
		var bytes: PackedByteArray = _peer.get_packet()
		_receive(from, bytes)
	if _peer != null and not _end_after_poll.is_empty():
		_end(_end_after_poll)
	if _peer == null:
		return
	var now: int = Time.get_ticks_msec()
	if state == State.JOINING and (now - _join_started > int(join_timeout * 1000.0) \
			or _peer.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED):
		_end(NOT_FOUND)
	elif state == State.HOSTING:
		_drop_slow_and_refused(now)


func _drop_slow_and_refused(now: int) -> void:
	for id: int in _waiting.keys():
		if now - _waiting[id] > int(hello_timeout * 1000.0):
			_warn_once(id, "said no hello, dropped")
			_waiting.erase(id)
			_peer.disconnect_peer(id)
	for id: int in _refused.keys():
		if now >= _refused[id]:
			_refused.erase(id)
			_peer.disconnect_peer(id)


func _connect_peer_signals() -> void:
	_peer.peer_connected.connect(_on_peer_connected)
	_peer.peer_disconnected.connect(_on_peer_disconnected)


func _on_peer_connected(id: int) -> void:
	var packet_peer: ENetPacketPeer = _peer.get_peer(id)
	packet_peer.set_timeout(0, int(drop_after_ms * 0.5), drop_after_ms)
	if state == State.HOSTING:
		if not is_home_address(packet_peer.get_remote_address()):
			# Listening on every network can include one outside the home: drop it right after
			# this poll (dropping inside poll is not safe), and tell it nothing.
			_warn_once(id, "is not on the home network, dropped")
			_refused[id] = Time.get_ticks_msec()
			return
		_waiting[id] = Time.get_ticks_msec()
	elif state == State.JOINING and id == 1:
		var hello: Dictionary = {"t": "hello", "game": GAME_ID, "v": version, "name": _my_name, "team": _my_team}
		if tells_titans:
			hello["titans"] = known_titans()
		_send(1, hello)


func _on_peer_disconnected(id: int) -> void:
	if state == State.HOSTING:
		_waiting.erase(id)
		_refused.erase(id)
		_last_said.erase(id)
		_message_counts.erase(id)
		_warned.erase(id)
		if players.erase(id):
			_send_lobby()
			players_changed.emit()
			player_left.emit(id)
	elif id == 1:
		if state == State.JOINING:
			_end_after_poll = NOT_FOUND
		else:
			_end_after_poll = HOST_LEFT if _host_said_bye else LOST


func _receive(from: int, bytes: PackedByteArray) -> void:
	if state == State.HOSTING and (_refused.has(from) or not _within_rate(from)):
		return
	if bytes.size() > (MAX_PACKET if state == State.HOSTING else MAX_HOST_PACKET):
		_warn_once(from, "sent a %d-byte message, dropped" % bytes.size())
		if state == State.HOSTING:
			# Refused at once, so a hello queued behind the big message is not welcomed.
			_waiting.erase(from)
			_refused[from] = Time.get_ticks_msec()
		return
	# JSON.parse_string would log an engine error for junk; a JSON object reports it quietly.
	var json := JSON.new()
	var message: Variant = json.data if json.parse(bytes.get_string_from_utf8()) == OK else null
	if not message is Dictionary or not (message as Dictionary).get("t") is String:
		_warn_once(from, "sent an unreadable message, ignored")
		return
	if state == State.HOSTING:
		_host_receive(from, message)
	elif from == 1:
		_joiner_receive(message)


func _host_receive(from: int, message: Dictionary) -> void:
	var kind: String = message["t"]
	if _waiting.has(from):
		if kind != "hello":
			_warn_once(from, "sent a message before hello, ignored")
			return
		_waiting.erase(from)
		_welcome(from, message)
	elif players.has(from) and kind == "say":
		_host_says(from, message.get("what"))
	elif players.has(from) and kind == "to":
		_pass_on(from, message.get("to"), message.get("m"))
	elif players.has(from) and kind == "team":
		_team_changed(from, clean_team(message.get("team")))
	else:
		_warn_once(from, "sent an unexpected message, ignored")


func _welcome(from: int, hello: Dictionary) -> void:
	var their_version: Variant = hello.get("v")
	if not hello.get("game") is String or hello["game"] != GAME_ID:
		_refuse(from, "game")
	elif not (their_version is float or their_version is int) or float(their_version) != float(version):
		_refuse(from, "version")
	elif players.size() >= MAX_PLAYERS:
		_refuse(from, "full")
	else:
		players[from] = {"name": _unique_name(clean_name(hello.get("name"))), "team": clean_team(hello.get("team")), "host": false, "seat": _next_seat}
		_note_titans(players[from], hello.get("titans"))
		_next_seat += 1
		_send(from, {"t": "welcome", "you": from})
		_send_lobby()
		players_changed.emit()


## Keeps what a player's game said it knows with their entry (nothing when it did not say).
func _note_titans(entry: Dictionary, raw: Variant) -> void:
	var known: Variant = clean_known(raw)
	if known != null:
		entry["titans"] = known


## Two players with the same name (two ROGs both "ROG player") become "ROG player" and "ROG player 2".
func _unique_name(wanted: String) -> String:
	var taken: Array = players.values().map(func(p: Dictionary) -> String: return p["name"])
	if not wanted in taken:
		return wanted
	var n: int = 2
	while true:
		var suffix: String = " %d" % n
		var candidate: String = wanted.left(MAX_NAME - suffix.length()) + suffix
		if not candidate in taken:
			return candidate
		n += 1
	return wanted


func _refuse(from: int, why: String) -> void:
	_send(from, {"t": "refuse", "why": why, "v": version})
	_refused[from] = Time.get_ticks_msec() + 1000


func _host_says(from: int, what: Variant) -> void:
	if not what is String or not what in SAYINGS:
		_warn_once(from, "sent an unknown saying, ignored")
		return
	var now: int = Time.get_ticks_msec()
	if _last_said.has(from) and now - _last_said[from] < int(SAY_GAP * 1000.0):
		return
	_last_said[from] = now
	_send_to_players({"t": "said", "from": from, "what": what})
	said.emit(str(players[from]["name"]), what)


## Sends a trade or fight message to player `to` (the host passes a joiner's on to another joiner).
## True when the message went out (to the player, or to the host to pass on).
func send_to(to: int, message: Dictionary) -> bool:
	if not is_in_lobby() or to == my_id or not players.has(to) or not is_deal_message(message):
		return false
	if state == State.HOSTING:
		if not _connected(to):
			return false
		_send(to, {"t": "from", "from": 1, "m": message})
	else:
		_send(1, {"t": "to", "to": to, "m": message})
	return true


## True for a message a deal may send: an object whose "k" is one of DealDesk.KINDS. What is inside
## is checked by the DealDesk or FightReferee that takes it.
static func is_deal_message(m: Variant) -> bool:
	return m is Dictionary and (m as Dictionary).get("k") is String and (m as Dictionary)["k"] in DealDesk.KINDS


## Host: a joiner's deal message, for the host itself (to 1) or passed on to another joiner. The
## referee's kinds only ever come from the host, so a joiner cannot send them.
func _pass_on(from: int, to: Variant, m: Variant) -> void:
	if not (to is float or to is int) or not is_deal_message(m) or (m as Dictionary)["k"] in DealDesk.REFEREE_KINDS:
		_warn_once(from, "sent a bad trade or fight message, ignored")
		return
	var target: int = int(to)
	if target == from or not players.has(target):
		return
	if target == 1:
		got.emit(from, m)
	elif not (m as Dictionary)["k"] in DealDesk.REFEREE_TAKES and _connected(target):
		_send(target, {"t": "from", "from": from, "m": m})


func _connected(id: int) -> bool:
	var packet_peer: ENetPacketPeer = _peer.get_peer(id) if _peer != null else null
	return packet_peer != null and packet_peer.get_state() == ENetPacketPeer.STATE_CONNECTED


func _send_lobby() -> void:
	_send_to_players({"t": "lobby", "players": player_list().map(func(p: Dictionary) -> Dictionary:
		var entry: Dictionary = {"id": p["id"], "name": p["name"], "team": p["team"], "host": p["host"]}
		if p.has("titans") and tells_titans:
			entry["titans"] = p["titans"]
		return entry)})


func _joiner_receive(message: Dictionary) -> void:
	match message["t"]:
		"welcome":
			if state == State.JOINING and (message.get("you") is float or message.get("you") is int):
				my_id = int(message["you"])
				state = State.IN_LOBBY
				joined.emit()
		"refuse":
			_end(_refusal_text(message))
		"lobby":
			if state == State.IN_LOBBY:
				_take_lobby(message.get("players"))
		"said":
			var from: Variant = message.get("from")
			var what: Variant = message.get("what")
			if (from is float or from is int) and players.has(int(from)) and what is String and what in SAYINGS:
				said.emit(str(players[int(from)]["name"]), what)
		"from":
			var sender: Variant = message.get("from")
			var m: Variant = message.get("m")
			if (sender is float or sender is int) and players.has(int(sender)) and int(sender) != my_id and is_deal_message(m):
				got.emit(int(sender), m)
		"bye":
			_host_said_bye = true
			_end(HOST_LEFT)
		_:
			_warn_once(1, "the host sent an unexpected message, ignored")


func _refusal_text(message: Dictionary) -> String:
	match message.get("why"):
		"version":
			var host_version: Variant = message.get("v")
			if (host_version is float or host_version is int) and int(host_version) < version:
				return NEWER
			return OLDER
		"full":
			return FULL
		_:
			return NOT_THIS_GAME


## A joiner takes the host's list, checked the same way the host checks joiners.
func _take_lobby(raw: Variant) -> void:
	if not raw is Array:
		return
	var fresh: Dictionary[int, Dictionary] = {}
	for item: Variant in raw:
		if fresh.size() >= MAX_PLAYERS or not item is Dictionary:
			continue
		var entry: Dictionary = item
		var id: Variant = entry.get("id")
		if not (id is float or id is int):
			continue
		fresh[int(id)] = {"name": clean_name(entry.get("name")), "team": clean_team(entry.get("team")), "host": int(id) == 1, "seat": fresh.size()}
		_note_titans(fresh[int(id)], entry.get("titans"))
	var gone: Array[int] = []
	for id: int in players:
		if not fresh.has(id):
			gone.append(id)
	players = fresh
	players_changed.emit()
	for id: int in gone:
		player_left.emit(id)


## Host: sends to everyone in the lobby, never to devices that have not said hello or were refused.
func _send_to_players(message: Dictionary) -> void:
	for id: int in players:
		if id == my_id:
			continue
		# Two players leaving at once: the second is still listed while its connection is gone.
		var packet_peer: ENetPacketPeer = _peer.get_peer(id)
		if packet_peer != null and packet_peer.get_state() == ENetPacketPeer.STATE_CONNECTED:
			_send(id, message)


## Host: true while `from` stays within MAX_MESSAGES_PER_SECOND; past it the device is dropped.
func _within_rate(from: int) -> bool:
	var now: int = Time.get_ticks_msec()
	var count: Array = _message_counts.get(from, [now, 0])
	if now - int(count[0]) >= 1000:
		count = [now, 0]
	count[1] = int(count[1]) + 1
	_message_counts[from] = count
	if int(count[1]) <= MAX_MESSAGES_PER_SECOND:
		return true
	_warn_once(from, "sent too many messages, dropped")
	_refused[from] = now
	return false


## Logs a problem with one device once (never what it sent, which could be anything).
func _warn_once(id: int, what: String) -> void:
	if _warned.has(id):
		return
	_warned[id] = true
	push_warning("Multiplayer: device %d %s" % [id, what])


func _send(to: int, message: Dictionary) -> void:
	if _peer == null:
		return
	_peer.transfer_mode = MultiplayerPeer.TRANSFER_MODE_RELIABLE
	_peer.set_target_peer(to)
	_peer.put_packet(JSON.stringify(message).to_utf8_buffer())


func _end(reason: String) -> void:
	_close()
	ended.emit(reason)


func _close() -> void:
	if _peer != null:
		_peer.close()
		_peer = null
	state = State.IDLE
	my_id = 0
	players = {}
	_waiting.clear()
	_refused.clear()
	_last_said.clear()
	_message_counts.clear()
	_warned.clear()
	_host_said_bye = false
	_end_after_poll = ""
