Tank Roguelike

Setup:  pip install -r requirements.txt   (pygame-ce also works)
Run:    python main.py

Screen:     F11 or Alt+Enter switches fullscreen, and the game remembers it. Retro pixel is sharpest at 960x720, 1920x1080, 2560x1440 and 3840x2160.
Music:      M turns it on or off. There are four tunes: menus, combat, bosses and victory.
Options:    volumes, music, screen shake, fullscreen and plane controls, from the menu or while paused. They are kept in saves/options.json,
            which then replaces "volume", "music_volume" and "fullscreen" in settings/settings.json.
Menu:       New run picks a mode: tanks, planes or ships. You can also load or delete a saved run, look at Past Saves (lost or finished runs), play the
            tutorial, or see the controls
Saving:     automatic at the start of each shop and whenever a level is won or a life is lost.
            Quitting during combat goes back to the last of these. Files are in saves/.
Records:    a button on Past Saves shows the deepest Position, most gold and fastest victory (time in combat) in each mode. They are in
            saves/records.json. Runs that use a test key can't set records.
Closing:    the X at the top right of every screen, which asks first. During combat, pause with ESC to see it. Closing in the
            shop also keeps anything you bought there.
Flow:       map -> level preview -> shop -> combat -> rewards -> map
            Beating the final boss at Position 12 makes the run a victory. You can finish it there, or later from the map, or carry on
            (the first level and replays skip the shop; losing a life goes back to that level's preview)
            The shop's Preview button shows the level again, then goes back to the same shop. Hover over your upgrades to see what they do
Ships:      a third mode, unlocked by beating a boss from each category in one plane run, or with the
            button on the page where you choose a mode.
Planes:     a second mode, unlocked by beating a boss from each category in one tank run, or with the
            button on the page where you choose a mode. How planes steer is chosen in Options. The unlock is kept in saves/unlocks.json;
            delete that file to lock it again
Mastery:    beating a boss level for the first time in a run earns 1 point for each of its paths. Spend them from the
            menu on upgrades that new runs start with, or refund them. Each mode has its own points and upgrades. Kept in saves/mastery.json; delete it to start again
Challenges: each mode has seven levels, A to G, and each keeps the changes of the ones before it. Beating the final boss unlocks the next one
            in that mode. Each has its own Mastery. Convert points on the Mastery screen swaps 1 of all four paths for 1 of your choice on
            the challenge before or after. Kept in saves/unlocks.json
Map:        click a level, drag to move, wheel to zoom. ? marks a level where two paths
            merge and only one of them has been beaten. Esc in the preview goes back.
Goals:      a flag on the map marks a level that is won some other way than destroying every enemy. Hover over it, or over
            the goal in the preview, to see how
Combat:    WASD move, mouse aim, LMB bullet, RMB bomb/wall/big bullet/decoy/portal,
            Space shield, Shift dash/jump/grapple/tunnel, Esc pause. Outside combat, Space continues to the next screen
Testing:    on the map: B beats the level under the pointer (with its rewards)
            (boss levels beaten with B give Mastery too, which is kept)
            in preview: R new walls and enemies, T the same with stronger enemies
            G +10 gold on the map, in preview and in the shop. Set "debug_keys": false in settings/settings.json to turn off.

main.py  starts the game, and holds its screens

settings/
    settings.json      speeds, sizes, timings, map
        enemy_roam_tiles: nearest and furthest an enemy picks to roam to
        map_fork_chance: chance a level leads to two more
        map_merge_share: share of merged levels
        map_ring_cap: most levels at each Position, times the Position
        mastery_per_boss: Mastery for each path of a boss level
        layout_chance: how often a level uses a wall layout. The rest have only random walls
        layout_path_favour: how many times more likely a path's own layouts are
        layout_extra_walls: fewest and most random walls added to a layout, doubled at Positions 3, 5, 7 and so on
        level_goals: false makes every level "destroy all enemies", including ones already revealed in a saved run
        level_goal_chance: how often a normal level has its own goal     level_goal_extra_enemies: more enemies on those levels
        enemies_share_upgrades: true gives every normal enemy in a level the same upgrades, false gives each its own.
            It only affects levels revealed after it is changed. Bosses always have their own
    layouts.txt        the wall layouts, drawn in text. The rules for changing them are at the top of the file
    text.json          the wording of the screens, buttons, tutorial and messages. Change the text on the right of each colon, and keep the
        {words in curly brackets}, which the game fills in. Longer text may not fit its button
    goals.json         the goal for each path (A attack, D defence, S speed, U utility)
        enabled: false turns off just that goal
        amount: seconds, hits or gears, plus per_position for each Position, up to most
        hits, hits_per_position: how much the base can take     ship_hits: times that for the Ships mode
        extra_hits: added to the hits of the base or command post last, whatever the Position or mode
        guard_tiles: how close the guards stay to the command post
    colours.json       every colour in the game, as red, green and blue from 0 to 255. One missing from menus, both or retro shows as
        bright pink. Keep the names as they are, and don't take any out of the other parts
        menus: backgrounds, buttons, text and Shop cards     paths: the four paths on the map, Shop and Mastery screens
        tanks: the player, friendly tanks and decoys, and the enemies in order
        levels: the floor, walls and features of each path, in the same layout as terrain.json
            colour, edge: the feature itself     decal_colour: the floor pattern     pairs: linked tunnels     ships_sea: the sea
        effects: bullets, debris, the foam behind ships and steam     both, retro: other things in combat
        sprites: the letters in sprites.json's pictures
    upgrades.json      every upgrade: cost, category, modes, requirements, enemy_weight, limits
        modes: which modes it is in: "T" for tanks, "P" for planes, "S" for ships, "R" for trains, or several, as in "TPSR". "" turns it off
        enemy_cost: what enemies pay for it, if that is different from its cost     enemy_description: the same for what it says about them
        not_for: enemy types it doesn't suit, as in ["heavy", "sniper"]. Levels with one of them never pick it for enemies
        planes, ships, trains: a different name, description or limits for that mode
        limits: the numbers it uses. {1} in a description shows the first, {2} the second
    enemies.json       the special types of enemy. Changes to the first three lines only affect levels revealed afterwards
        enabled: false makes every enemy basic, including in levels already revealed
        most_percent: the most enemies in a level that can have a type, rounded down. The final boss's level has one of each instead
        chance: how likely each of those places is to be used, as a %
        from: the first Position     weight: how common it is next to the others     most: the most in one level
        size, speed, bullet_speed, turret_turn (how fast its gun turns): % of a basic enemy's
        reload: % of a basic enemy's time between shots, so higher is slower
        limits: sniper - seconds of warning, seconds the line holds still, distance it keeps in tiles
                rusher - most tiles it shoots from, tiles it backs off at, seconds it backs off for
                heavy - width of its plate in degrees     support - seconds between shields, reach in tiles, most at once
    challenges.json    the Challenge Levels. Changes to B, C, D and G only affect levels revealed afterwards
        unlock_all: true opens every challenge in every mode, for testing     convert_cost: points of each path that a conversion takes
        levels: in order, from the easiest. Swap the "rule", "description" and "limits" of two lines to change the order of the rules
        limits: more_enemies - how many     special_enemies - first Position for the Heavy, most special enemies as a %     enemy_gold - extra gold for upgrades
                basic_prices - gold added to Basic upgrades, and to each paid re-roll     deposit - gold to see each Shop
                extra_enemies - how many fewer extra enemies than usual ones
    bosses.json        the four bosses: names, descriptions and limits (the numbers they use)
        minelayer: seconds between mines, most mines, seconds to arm, trigger distance in tiles, seconds to explode
        mortar: shells, seconds between volleys, seconds in the air, blast in tiles, spread in tiles
        ram: seconds stunned, seconds of warning, speed (times normal), seconds between charges
        mother_tank: tanks released at the end, their size (times normal)
        boss_extra_hits in settings.json: hits a boss takes on top of the usual one
    finals.json        the final boss, one for each kind of boss
        enabled: false makes them normal bosses     position: where they appear     bigger_percent: extra floor in their arena
        upgrades: by internal_name, with how many of each. Any that aren't for a mode are left out there
        limits: minelayer - how fast mines creep (a tile is 48), from how many tiles     mortar - seconds of fire, its size (times the blast)
                ram - bullets in the ring     mother_tank - seconds between calls, most small tanks at once
        The first three lines and upgrades only affect levels revealed afterwards
    arenas.txt         the final boss's arenas, drawn in text. The rules for changing them are at the top of the file
    terrain.json       what each path adds to its levels (S speed, D defence, A attack, U utility)
        share: how much of the open floor it covers, plus share_per_position for each Position, up to most_share
        merged_share: how much of that is used when a level has two paths
        ships_sea: the ripples of the water on every level in the Ships mode
        patch: smallest and largest patch, in tiles     gap: empty tiles between patches
        clear: tiles kept free around where tanks start
        limits: ice - % faster, grip (lower is more slippery)     barrels - blast in tiles, delay between barrels
                launchers (jump pads) - distance in tiles, seconds in the air
                wind - push as % of a plane's starting speed
                clouds - distance planes are seen from in tiles, seconds a plane shows for after shooting
        planes: an extra feature that is only in Planes mode, with the same settings (and lane_width in tiles, for wind)
        ships: what the feature becomes in the Ships mode
            limits: floes (ice) - pushes to break it, seconds between pushes     sea_mines - as for barrels
                    whirlpools - seconds spinning, most tiles thrown, speed thrown at
        trains: the same for the Trains mode
            limits: boost_rails (ice) - % faster     fuel_wagons - as for barrels
        theme: tint (how much the background changes, 0 to 1),
               and decal, a small floor pattern drawn with x, with its chance per tile
    effects.json       screen shake, pauses, debris and track marks. 0 turns any of them off
        shake: strength for each event, the most allowed, and how long the strongest takes to settle
        pause: seconds the game holds still     debris: pieces for each event, their speed, size and life
        wake: the foam behind ships - distance between puffs, their size, and how long they last
        steam: the same for trains
        tracks: distance between marks, how dark they are, and the most kept per fight (0 for none)
    planes.json        the Planes mode
        speed, bullet_speed: % of a tank's
        controls: the two choices in Options, bank (Quick bank) and slip (Side-slip), with their name and hint
            turn_degrees: how fast the player turns, each second     slide_speed: % of the plane's speed, for Q and E
        enemy_turn_degrees: the same for how fast enemy planes are drawn turning
        ignores: level features planes aren't affected by (ice, water, launchers)
        unlock_button: false hides its Unlock now button     about: its text when choosing a mode     words: what is said instead of tank, drive and so on
    ships.json         the Ships mode
        speed, bullet_speed, length, width: % of a tank's     hits: how many a ship takes
        repair_cost: gold for each hit in the Shop     max_bullets: use an even number, as each shot is two
        turn_degrees, enemy_turn_degrees: how fast ships turn, each second
        mines_explode_on_touch: false makes ships stop at sea mines instead     unlock_button, about, words: as for planes
    trains.json        the Trains mode
        speed, bullet_speed: % of a tank's     carriages, enemy_carriages, boss_carriages: how many each starts with
        friendly_carriages: the same for trains from the Friendly upgrade, on either side
        faster_per_carriage_lost: % faster for each     repair_cost: gold for each carriage in the Shop
        carriage_gap: tiles between carriages     brake_speed: % of normal speed while braking
        start_delay: seconds the player's train waits at the start     blocked_seconds: how long a blocked train waits before going back
        max_bullets, unlock_button, about, words: as for ships
    achievements.json  names and descriptions
        group: 1 is unlocked by Achievements, 2 and up by each More Achievements     gold: what it pays
        limits (Speedrun): seconds, extra seconds for each Position
    font.json, sprites.json  pixel font and artwork

python/
    core.py      combat and AI          upgrades.py  shop and rewards
    levelmap.py  the branching level map    saves.py  save files and Past Saves
    gfx.py       draws the retro pixel look (the old toy look is in _archive/toy, which the game doesn't use)
    canvas.py    fits the screens to the window's size
    modes.py     the other modes' settings, words and unlocks    mastery.py  points kept between runs
    challenges.py  the Challenge Levels' rules              records.py   the best runs in each mode
    goals.py     level goals other than destroying every enemy
    enemy_types.py  the Sniper, Rusher, Heavy and Support
    trains.py    how trains move and their carriages
    layouts.py   reads the wall layouts and arenas, and builds levels from them
    terrain.py   places ice, water, barrels and jump pads
    effects.py   shake, debris and tracks   ground.py    draws the floor and keeps it
    bosses.py    the bosses' special moves  tutorial.py  the tutorial's levels
    audio.py     sounds and music       options.py   the Options screen's settings
    wording.py   reads text.json        colours.py   reads colours.json
    __init__.py  where the settings and save folders are
