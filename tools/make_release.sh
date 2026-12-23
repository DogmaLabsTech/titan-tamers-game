#!/usr/bin/env bash
# Builds the downloads: build/Titan-Tamers-Windows.zip, -Mac.zip and -Linux.zip, and SHA256SUMS.txt.
# Needs `godot` 4.7 with its export templates, zip and sha256sum on PATH. Run it on a clean commit.
# It publishes nothing. The names stay the same in every version: the README links to them.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -n "$(git status --porcelain)" ]; then echo "make_release: commit or put away your changes first" >&2; exit 2; fi
rm -rf build
mkdir -p build/windows build/linux build/mac

for try in 1 2; do godot --headless --path . --import >build/import.log 2>&1 || true; done
if grep -E 'SCRIPT ERROR|^ERROR|Parse Error' build/import.log; then echo "make_release: the import failed" >&2; exit 1; fi

# Godot can end well and still have failed, so the log decides.
export_for() {
	godot --headless --path . --export-release "$1" "$2" >"build/$1.log" 2>&1 || { cat "build/$1.log"; exit 1; }
	if grep -E 'SCRIPT ERROR|^ERROR' "build/$1.log" || [ ! -s "$2" ]; then echo "make_release: $1 failed" >&2; exit 1; fi
}
export_for Windows "build/windows/Titan Tamers.exe"
export_for Linux "build/linux/Titan Tamers.x86_64"
export_for Mac build/Titan-Tamers-Mac.zip

godot --headless --path . --script tools/licence_text.gd -- "$PWD/build/Licences.txt" >build/licences.log 2>&1
[ -s build/Licences.txt ] || { cat build/licences.log; exit 1; }

(cd build/windows && zip -q -9 ../Titan-Tamers-Windows.zip "Titan Tamers.exe")
(cd build/linux && chmod +x "Titan Tamers.x86_64" && zip -q -9 ../Titan-Tamers-Linux.zip "Titan Tamers.x86_64")
cd build
for system in Windows Linux Mac; do zip -q -9 "Titan-Tamers-$system.zip" Licences.txt; done
sha256sum Titan-Tamers-*.zip >SHA256SUMS.txt
ls -l Titan-Tamers-*.zip
