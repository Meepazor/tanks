Tank Roguelike

Setup:  pip install -r requirements.txt   (pygame-ce also works)
Run:    python main.py

Flow:       level preview -> shop (not before the first level) -> combat -> rewards
Combat:     WASD move, mouse aim, LMB bullet, RMB bomb/wall/big bullet,
            Space shield, Shift dash, Esc pause (Q restarts the run)
Testing:    in preview: Up/Down Position, R new map, G +10 gold, T stronger enemies
            (G also works in the shop). Set "debug_keys": false in settings.json to turn off.

settings.json      speeds, sizes, timings       tanks.json   colours and shapes
upgrades.json      every upgrade: cost, category, requirements, enemy_weight
achievements.json  names and descriptions
font.json, sprites.json  pixel font and artwork
gfx.py  retro pixel look      toy.py  toy box look (chosen at the start of each run)
core.py  combat and AI    upgrades.py  shop and rewards    main.py  screens    audio.py  sounds

Not built yet: the branching level map, saving and Past Saves.
