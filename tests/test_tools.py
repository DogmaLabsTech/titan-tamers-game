"""Tests for the Python helpers (run by tests/check.sh: python3 -m unittest tests/test_tools.py)."""

import importlib.util
import pathlib
import shutil
import sys
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_make_music() -> types.ModuleType:
    """The music maker, imported only here: it needs numpy, which the other tests do not."""
    sys.path.insert(0, str(ROOT / "scripts" / "game" / "sound"))
    return importlib.import_module("make_music")


@unittest.skipUnless(importlib.util.find_spec("numpy"), "needs numpy")
class GameAudioFiles(unittest.TestCase):
    """The game's music and sounds (scripts/game/sound/make_music.py, assets/audio/game)."""

    def setUp(self) -> None:
        self.mm = load_make_music()

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
    def test_committed_files_pass_the_check(self) -> None:
        self.assertEqual(self.mm.check_files(ROOT / "assets" / "audio" / "game"), [])

    def test_a_click_at_the_loop_join_is_found(self) -> None:
        t = self.mm.np.arange(32000) / self.mm.RATE
        # Four whole turns, so it loops; the join falls on a gentle part of the wave.
        smooth = self.mm.np.sin(2 * self.mm.np.pi * 4 * t + 1.2)[:, None] * 0.3
        join, usual = self.mm.loop_join(smooth)
        self.assertLessEqual(join, usual)
        clicked = smooth.copy()
        clicked[-50:] = 0.0
        join, usual = self.mm.loop_join(clicked)
        self.assertGreater(join, usual)

    def test_every_tune_fills_its_bars(self) -> None:
        for song in self.mm.songs() + self.mm.jingles():
            with self.subTest(song=song.name):
                self.assertTrue(self.mm.song_parts(song))


if __name__ == "__main__":
    unittest.main()
