class_name SafeWrite
extends RefCounted
## Writes a file so that a full disk or a crash never costs the good one: the new contents go to
## <file>.tmp, are read back and compared, and only then renamed into place. Reading back is the only
## way to know: Godot does the real write in close() and says nothing when it fails there.
## Used for the save, the settings and the drawings.

## Puts the bytes into a file. Tests swap it for one that writes only a part and still says OK, as a
## full disk does.
static var store: Callable = store_bytes


static func store_bytes(path: String, bytes: PackedByteArray) -> Error:
	var file: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_buffer(bytes)
	file.close()
	return OK


## Writes `bytes` into place. On an error `path` is as it was and no .tmp is left.
static func write(path: String, bytes: PackedByteArray) -> Error:
	var made: Error = make_temp(path, bytes)
	return made if made != OK else put_in_place(path)


## The first half of write(): <path>.tmp, checked.
static func make_temp(path: String, bytes: PackedByteArray) -> Error:
	var tmp: String = path + ".tmp"
	var stored: Error = store.call(tmp, bytes)
	if stored != OK:
		push_warning("SafeWrite: cannot write %s (%s)" % [tmp, error_string(stored)])
		return stored
	if FileAccess.get_file_as_bytes(tmp) != bytes:
		push_warning("SafeWrite: %s was not written whole (disk full?); the old file is untouched" % tmp)
		DirAccess.remove_absolute(tmp)
		return ERR_FILE_CANT_WRITE
	return OK


## The second half of write(): renames <path>.tmp to <path>.
static func put_in_place(path: String) -> Error:
	var moved: Error = DirAccess.rename_absolute(path + ".tmp", path)
	if moved != OK:
		push_warning("SafeWrite: could not move %s.tmp into place (%s)" % [path, error_string(moved)])
		DirAccess.remove_absolute(path + ".tmp")
	return moved


## Copies a file in the same safe way, so a backup is never replaced by half a one.
static func copy(from: String, to: String) -> Error:
	var bytes: PackedByteArray = FileAccess.get_file_as_bytes(from)
	if bytes.is_empty() and FileAccess.get_open_error() != OK:
		return FileAccess.get_open_error()
	return write(to, bytes)
