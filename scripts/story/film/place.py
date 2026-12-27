"""Where things are: the game's assets, and WORK, the folder for what the film needs and makes (FILM_WORK, or
~/titan-film). Nothing in WORK belongs in the repository."""

import os

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
ASSETS = os.path.join(GAME, 'assets') + '/'
WORK = os.environ.get('FILM_WORK', os.path.expanduser('~/titan-film')) + '/'
for sub in ('frames', 'snd', 'out'):
    os.makedirs(WORK + sub, exist_ok=True)
