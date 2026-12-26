Tank Roguelike

Setup:  pip install -r requirements.txt   (pygame-ce also works)
Run:    python main.py

Screen:     F11 or Alt+Enter switches fullscreen. Set "fullscreen": true in settings/settings.json
            to start that way. Retro pixel is sharpest at 960x720, 1920x1080, 2560x1440 and 3840x2160.
Music:      M turns it on or off. Set "music_volume" in settings/settings.json (0 for none).
Menu:       start a new run, load or delete a saved one, or look at Past Saves (lost runs)
Saving:     automatic at the start of each shop and whenever a level is won or a life is lost.
            Quitting at any other time goes back to the last of these. Files are in saves/.
Flow:       map -> level preview -> shop -> combat -> rewards -> map
            (the first level and replays skip the shop; losing a life goes back to that level's preview)
Map:        click a level, drag to move, wheel to zoom. ? marks a level where two paths
            merge and only one of them has been beaten. Esc in the preview goes back.
Combat:    WASD move, mouse aim, LMB bullet, RMB bomb/wall/big bullet/decoy/portal,
            Space shield, Shift dash/jump/grapple/tunnel, Esc pause (then Q for the menu)
Testing:    on the map: B beats the level under the pointer (with its rewards)
            in preview: R new walls and enemies, T the same with stronger enemies
            G +10 gold on the map, in preview and in the shop. Set "debug_keys": false in settings/settings.json to turn off.

main.py  starts the game, and holds its screens

settings/
    settings.json      speeds, sizes, timings, map
        map_fork_chance: chance a level leads to two more
        map_merge_share: share of merged levels
        map_ring_cap: most levels at each Position, times the Position
    tanks.json         colours and shapes
    upgrades.json      every upgrade: cost, category, requirements, enemy_weight, limits
        limits: the numbers it uses. {1} in a description shows the first, {2} the second
    achievements.json  names and descriptions
    font.json, sprites.json  pixel font and artwork

python/
    core.py      combat and AI          upgrades.py  shop and rewards
    levelmap.py  the branching level map    saves.py  save files and Past Saves
    gfx.py       retro pixel look       toy.py       toy box look (chosen at the start of each run)
    canvas.py    fits the screens to the window's size
    audio.py     sounds and music       __init__.py  where the settings and save folders are
