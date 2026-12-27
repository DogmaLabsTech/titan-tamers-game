# Working on Titan Tamers

Welcome! This page takes you from nothing to your first pull request. What the game is, and what every folder holds,
is in `docs/how-it-works.md`.

## 1. Before you start
Read `NOTICE.md` first. You may read this code and offer changes to this game; you may not use it anywhere else, and the
notice says what happens to work you send in. You need a free GitHub account and nothing else: you work in your own fork
(GitHub's "Fork" button) and send a pull request from there.

## 2. Install the tools

| Tool | Needed for | Notes |
|---|---|---|
| Git | everything | the first download is a few hundred MB |
| Godot 4.7, the standard build | playing, building scenes, tests | not the .NET build: the game is GDScript only. `godot` must be on your PATH for the check |
| Python 3 | the automatic check | with `numpy` and `ffmpeg` it also checks the music; without them those tests are skipped |
| Blender 5.2 | changing a 3D model | skip it if you only write code |
| `xvfb-run` (Linux) | screenshots and the drawing-budget check | not needed to play |

The check is a bash script, so run it on Linux, on a Mac with bash 4 or newer and GNU `timeout`, or in WSL on Windows.
It has only been used on Linux so far. You can play the game and edit it in Godot on any of them.

## 3. Run the game

```
git clone <the address of your fork>
cd <the folder it made>
godot --headless --path . --import
godot --path .
```

The first import takes a while and prints a few theme errors, because the theme asks for its font before the font is
imported. They are gone on the next run.

Your save lives in Godot's own user folder, never in the repository.

## 4. Pick a card
1. Open the repository's Issues. Each card is an issue.
2. Choose an **open** card with no one assigned. `good first issue` marks the ones that suit a newcomer.
3. Read the whole card and its comments. A card that says work has started is taken.
4. Comment "I'd like to take this" and wait until it is assigned to you, so that no two people do the same work.

Have an idea or found a bug with no card? Open an issue before you build anything.

## 5. Make the change
Work on a branch of your own, never on `main`:

```
git switch main
git pull
git switch -c <card number>-<short name>
```

The rules that catch people out:
- **Never edit a `.tscn` scene by hand.** Each is made by the `build_*.gd` script beside it. Change the script, run it,
  and commit both. The check fails when they differ.
- **Stay in your section.** `story`, `dex`, `pack`, `multiplayer`, `upload` and `titans` each have their own folders
  under `scenes/`, `scripts/`, `assets/` and `tests/`. Shared files (`scripts/core/`, `data/`, `tools/`,
  `project.godot`, `tests/check.sh`) are used by every section: say in your pull request why yours needs one changed.
- **Every screen works with touch, mouse, keyboard and controller**, at 1366x1024 and at 1920x1080. Use the input
  actions (`ui_accept`, `ui_cancel`, `ui_left` and so on), never raw keys. A section's screen extends `SectionScreen` and
  keeps its `BackButton`, so that Back works everywhere.
- **Models are made in Blender by a script** and exported as `.glb`. The style is in `docs/art-style.md`, and what a
  titan has to reach is in `docs/titan-bar.md`.
- **Old saves must keep loading.** The save only ever gains fields.

## 6. Never commit these
- Photos of people, or names, addresses, schools or anything else that points to a real person.
- Passwords, keys, tokens, signing files.
- Art, sound, fonts or models you did not make, unless the licence allows it **and** you add them to `CREDITS.md` in
  the same pull request. Raw Mixamo files never go in, only the finished moves.

Deleting a file later does not remove it from the history, so look at `git diff --staged` before you commit.

## 7. Test it

One test, while you work (it prints `TEST PASS`):

```
godot --headless --path . --script tests/story/test_river.gd
```

The whole check, before you ask for a review:

```
tests/check.sh
```

It takes more than an hour today. On a small change, run your section's tests and say
in the pull request that you left the whole check to the reviewer. It
runs no shaders: after changing one, start the game and look.

GitHub runs no tests by itself yet, so what you write in the pull request is what the reviewer goes by.

## 8. Ask for a review
1. Push your branch to your fork and open a **draft** pull request into this repository's `main`. Write `Closes #<card number>` in it.
2. Say what changes for the player, how you tested it, and what you did not test. Add before and after pictures for
   anything you can see.
3. Press "Ready for review" when it is finished.
4. Someone other than the author reviews and merges it.

Keep a pull request to one card. If another open one changes the same file, say so: whichever merges second has to be
brought up to date.

## What is not in this repository
- **Stand-in art and sound.** Some pieces are plain stand-ins (`CREDITS.md`, "Stand-ins"). They are fine to test with;
  please don't polish them.
- **The Mixamo packs** that `scripts/story/blender/retarget_tamer.py` reads. Rebuilding the tamer's body moves needs your
  own free download from Mixamo and the folder's path in `TT_MIXAMO`. The finished moves are in
  `assets/story/tamer/tamer.glb`.
- **The tamer's base model** that `scripts/story/blender/build_tamer.py` starts from (`source/`): the shapes of the head, the
  shirt, the joggers and the shoes. The finished tamer is in `assets/story/tamer/`, and the game needs nothing else.
- **A home server.** Upload a Titan keeps drawings in its queue until one is set (`scripts/upload/home_client.gd`).
