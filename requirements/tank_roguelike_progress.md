# Tank Roguelike: Progress Against a Full Game

How the game compares with a typical ~£10 indie roguelike, as a frame of reference only. It isn't planned for sale.

**Last updated:** 30 December 2026

**Overall: about 60–65%** (was 35–40% at the first review)

These percentages are judgements based on the code, the design documents and simulated fights. They don't come from playing the game, so they can't say how fun or fair it feels. "100%" means what a player would expect for about £10, not perfection.

## Where it stands

| Area                            | First review | Now    | Why                                                                                                                                                 |
| ------------------------------- | ------------ | ------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| Upgrades and builds             | 80–90%       | 85–90% | 97 upgrades, many of which combine well.  Still the standout                                                                                        |
| Core systems (map, Shop, saves) | 70–80%       | 80%    | All working. The map only offers fights, with no other kinds of stop                                                                                |
| Enemies                         | 35%          | 60%    | Sniper, Rusher, Heavy and Support each look and fight differently in all four modes, mixed with basic enemies. Later levels bring no new types      |
| Level variety                   | 25%          | 75%    | Eight wall layouts, four themed paths with their own feature, colours and goal, and an arena for each final boss. Other bosses use ordinary levels  |
| Bosses                          | 15%          | 65%    | Four bosses with their own attacks, and a stronger final version of each with set upgrades and an extra effect. None has phases                     |
| Art, sound and feel             | 25%          | 40%    | Shake, debris, trails and four tunes. The art is still simple shapes, and the sounds are basic                                                      |
| Reasons to come back            | 15%          | 80%    | A final boss to beat for a victory, three modes to unlock, and six Challenge Levels in each mode, which change the rules and have their own Mastery |
| Teaching, options and controls  | 20%          | 65%    | Tutorial, controls page and options. No key rebinding or controller support                                                                         |
The overall figure isn't a plain average. Content, presentation and balance count for more, as they take most of the work in a finished game.

## How long it takes to 100%

**About 90 hours, most likely between 60 and 130.** Here, 100% means beating the Position 12 final boss on Challenge F in all four modes. Each challenge has to be beaten to unlock the next, so that is 24 final boss wins.

This is an estimate, not a measurement. Nobody has done it, and there is no recorded final boss win to time yet.

| Mode      | Lost runs before each win | Length of a lost run | Length of a win | Hours for A to F |
| --------- | ------------------------- | -------------------- | --------------- | ---------------- |
| Tanks     | 15–30                     | 6–7 minutes          | 20–25 minutes   | 11–24            |
| Planes    | 15–35                     | 6–7 minutes          | 20–25 minutes   | 11–27            |
| Ships     | 25–50                     | 7–8 minutes          | 28–30 minutes   | 20–43            |
| Trains    | 25–50                     | 6–7 minutes          | 20–25 minutes   | 17–38            |
| **Total** |                           |                      |                 | **about 60–130** |

- **Measured:** the 70 timed Past Saves up to 28 December average about 4.5 minutes a run (6–8 is used above, as harder challenges need deeper runs), and a typical level takes about 0.6 minutes in Tanks and Planes and 0.9 in Ships. Some may be shortened by the test keys
- **Guessed:** the number of lost runs, which matters most. The deepest of those runs beat Position 9. Ships and Trains have more because the computer player wins fewer fights in them. A win is taken as about 30 levels, as a run needs at least 13 and side levels earn gold. Trains have no timed runs, so they use the Tanks times
- **Skill:** someone who wins 1 run in 5 would need only about 20 hours
- **Mastery:** every challenge starts from 0, which adds lost runs early on. Converting points would save some of them

### Compared with other roguelikes

| Game               | Everything done, in hours |
| ------------------ | ------------------------- |
| Brotato            | 20–25                     |
| Vampire Survivors  | 35–45                     |
| **Tank Roguelike** | **60–130**                |
| Slay the Spire     | about 190                 |
| Balatro            | about 250                 |
These are players' own figures, copied by other sites from HowLongToBeat and TrueAchievements. Each game's "everything" is different, and they don't all cost exactly £10.

So the hours are in the normal range for the genre. **That doesn't make the game 100% of what a player would expect**, and it isn't counted in the overall figure above. Hours measure how much there is to repeat, not how much there is to see. Much of this time is replaying the same 12 Positions with one rule added, while the longer games above fill theirs with more characters, enemies, events and items. The gaps in the next section still apply.

## What's missing, in order

1. **Balance from real play.** The first upgrade check is in tank_roguelike_balance.md. The complaints that human testing raised most are being worked through in tank_roguelike_balance_plan.md. There are now 97 upgrades, four modes and four themed paths, and automated checks can only show that they work, not that they are fair. Trains, the final boss, Ships and the Challenge Levels have had the least testing. This matters more than any new feature.
2. **Other stops on the map.** Events, free repairs or risky trades would make choosing a route about more than its colour.
3. **Presentation.** More detailed art, richer sounds and more music. This is the largest remaining job, and the hardest to do with code alone.

New upgrades and new modes are the two things it needs least at the moment. Each one adds to the balancing in point 1.

## Is pygame still the right choice?

**Yes, for now.** The game is about 8,600 lines of Python, so moving to an engine such as Godot would mean rewriting a lot without adding anything the player would notice.

- **Speed:** a typical step of a fight takes about 0.2 ms. Drawing a busy level at 1080p typically takes about 9 ms of the 16.7 ms available for 60 frames a second
- **Limits:** very crowded fights (around 35–50 tanks) can still have an occasional slow moment, and 4K is close to the limit
- **When to reconsider:** for phone, console or web versions, for heavy lighting and particle effects, or for far more tanks on screen

The combat rules don't depend on pygame, so the drawing could be moved to the graphics card later without rewriting them.

## Making everything players see and hear yourself

A checklist for replacing all the visible and audible content that Claude made, while keeping the code. Tick things off as you replace them.

The rule used here: if a player can see, read or hear it, it's on the list. The code that puts it on the screen, the combat rules and the way levels are generated can stay.

### Already yours

Nothing to do for these, unless you want to change them.

- **Achievements:** all 12 names, and 10 of the descriptions, are word for word from your original document
- **Upgrades 1–49:** every name is yours, and most of the descriptions still have your wording. Four of them have since been removed
- **Names you asked for later:** Fire Bullet, Frost Bullet, Lightning Bullet and More Achievements
- **Path colours:** Speed, Attack and Defence are the RGB values from your original GDD. Brown for Utility was your choice, but Claude picked the exact shade
- **Ideas:** the Tanks, Planes and Ships modes, trains that speed up as they lose carriages, the final boss, what each path adds in tank mode, the four goals, and which actions make a sound in the original GDD
- **Some of `text.json`:** at least 10 lines that you have rewritten, such as "No active runs..."

**Not certain:** some content was in the project before the earliest session Claude has a record of, so there is no way to tell who made it. This is 8 of the Retro sprites (hull, turret, bomb, scrap, wall, crate, steel and floor), the pixel font, 7 of the sounds, and the basic Toy look. It is included below. Tick off anything you made yourself.

### Decide first

- [ ] **One look or two?** Retro and Toy need separate artwork for everything. Dropping one roughly halves the drawing, and is the biggest saving available
- [ ] **How strict to be about ideas.** Most of upgrades 50–100, the four bosses and the four special enemies were Claude's suggestions. Rewording them makes the text yours, but not the idea. If that matters to you, replace the ideas too
- [ ] **How strict to be about fonts.** Toy uses a font that comes with Windows, so nobody here made it. Using a font made by someone else is normal, even in hand-made games

### Code Claude would need to write first

The game can't load picture or sound files yet. Everything is drawn from letters in `sprites.json`, from shapes in the code, or from sums. These jobs add no content of their own.

- [ ] **Load pictures** (PNG) from an art folder, one set for each look. Anything missing keeps its current drawing, so you can replace one piece at a time
- [ ] **Recolour pictures**, so that one drawing of a tank works for you, friendly tanks, decoys and all the enemy colours
- [ ] **Load sounds and music** (WAV or OGG) from a sounds folder, in the same way
- [ ] **Load a font file** for either look
- [x] **Move the last words into `text.json`**, such as Shop, Map, Back, Delete, Paused, Speed and Tanks
- [x] **Move the last colours into a settings file**, `colours.json`: shields, portals, explosions, menu text and others
- [ ] **A list of what's left**, made by a script that reports every piece still using Claude's version

### 1. Words

You can do nearly all of this now, with only a text editor.

- [ ] `text.json`: about 290 pieces of wording on the menus, buttons, map, Shop, combat, results, tutorial and controls pages. The 16 under `problems` only appear in the terminal, when a settings file has a mistake
- [ ] `upgrades.json`: names and descriptions of 48 of the 52 upgrades added since your document, and the descriptions of the other 4
- [ ] `upgrades.json`: the 19 older descriptions that Claude reworded: Achievements, Short Fuse, Tank Bubble, Temporary Wall, Tank Engineering, More Bombs, Big Bullet, Many Grand Bullets, Bouncy Big Bullets, Bouncy Bullets, Rubber Bullets, More Bullets, Splitting, Interesting, Free Re-rolls, Friendly, Bombertank, Longer Dash and Extra Life. Most only had a word changed to a number
- [ ] `upgrades.json`: the 9 upgrades with their own Ships version, under `ships`, and the 3 with a Trains version, under `trains`
- [ ] `achievements.json`: the descriptions of Speedrun and Demolition Expert
- [ ] `bosses.json`: 4 names and descriptions
- [ ] `finals.json`: 4 names and effects
- [ ] `enemies.json`: 4 names and descriptions
- [ ] `goals.json`: 4 names, short lines and descriptions
- [ ] `terrain.json`: names and descriptions of the 4 level features, with their Planes, Ships and Trains versions
- [ ] `planes.json`, `ships.json` and `trains.json`: the text on the mode cards, the names and hints of the two plane controls, and the words that replace "tank" and "drive"
- [ ] The game's title, "Tank Roguelike", which is `title` in `text.json` and also shows on the window

Keep words in `{curly brackets}`, as the game fills those in. Leave every `internal_name` alone.

### 2. Colours

- [ ] `tanks.json`: you, friendly tanks, extra enemies, decoys and the 10 enemy colours, with 4 shades for each
- [ ] `tanks.json`: the menu colours, 9 for Retro (`ui`) and 9 for Toy (`ui_toy`), Toy's two temporary wall colours, and the shade of brown for Utility
- [ ] `terrain.json`: floor, wall, border and pattern colours for each path and for basic levels, the colours of each level feature, and the sea in Ships
- [ ] `terrain.json`: the small floor patterns (`decal`), drawn with `x` and `.`
- [ ] `effects.json`: the colours of debris, ship wakes and steam
- [ ] `colours.json`: 90 colours, for menu text (`menus`), both looks (`both`), Retro (`retro`) and Toy (`toy`)
- [ ] The colour of bullets, which is `bullet_colour` in `settings.json`

### 3. Tanks, planes, ships and trains

32 drawings for each look. For Retro, you can redraw them now by editing the letters in `sprites.json`. For Toy, they are shapes in `toy.py` and `toy_types.py`, so they need picture loading first. Draw them all facing right.

|            | Bodies                                 | Guns                                   |
| ---------- | -------------------------------------- | -------------------------------------- |
| **Tanks**  | Normal, Sniper, Rusher, Heavy, Support | Normal, Sniper, Rusher, Heavy, Support |
| **Planes** | Normal, Sniper, Rusher, Heavy, Support | Normal, Sniper, Heavy                  |
| **Ships**  | Normal, Sniper, Rusher, Heavy, Support | Normal, Sniper, Heavy                  |
| **Trains** | Normal, Sniper, Rusher, Heavy, Support | The same as the tanks                  |

Trains also have one carriage, which every type shares.

- [ ] Retro: 20 bodies and a carriage
- [ ] Retro: 11 guns
- [ ] Toy: 20 bodies and a carriage
- [ ] Toy: 11 guns
- [ ] What marks out each boss: the Minelayer's mine, the Mortar's barrel, the Ram's plate and the Mother Tank's lights. These are drawn over a normal tank, so you may prefer to give each boss its own body
- [ ] The Heavy's steel plate and the Rusher's exhaust flame

### 4. Level tiles and objects

For each look. Retro's floor, wall, crate, steel, bomb, gear and scrap are in `sprites.json`, so you can redraw them now. Everything else is drawn by code.

- [ ] **Walls:** normal wall, Temporary Wall, City Builder wall, and the marker on a Bounce Pad wall
- [ ] **Floor:** the floor tile, and the shadows of walls
- [ ] **Tanks:** ice, water, explosive barrel, jump pad
- [ ] **Planes:** wind arrows, clouds
- [ ] **Ships:** sea, islands, sea mine, ice (whole and cracked), whirlpool
- [ ] **Trains:** rails, boost rails, bridge, fuel wagon, tunnel (with the colours of each pair)
- [ ] **Goals:** the base, the command post, their hit counters, and gears
- [ ] **Objects:** bomb (normal and flashing), mine (light on and off), portals (two colours, linked and not), scrap
- [ ] **Shots:** normal and Big Bullets, the Fire, Frost and Lightning versions, and the Mortar's shell with its landing marker

### 5. Effects and markers

For each look, all drawn by code.

- [ ] **Explosions:** blasts, debris, lightning bolts and shock wave rings
- [ ] **Left on the ground:** track marks, ship wakes, steam, oil, frost, and the final Mortar's fire
- [ ] **Shields:** Front Shield, Full Shield, Tank Bubble, and a Support's shield with its beam
- [ ] **Rings:** armor, the Bounty target, and being protected by Reactive Armor or Rewind
- [ ] **Lines:** Laser Sight, a Sniper's aim, the Ram's path, and the grapple
- [ ] **On a tank:** stun stars, Drift and Slipstream streaks, smoke from damaged ships, jump and plane shadows, and the mound of earth or foam while underground or underwater
- [ ] **Movement:** the strength of the shake, the length of the pauses, and the amount of debris in `effects.json`

### 6. Font

- [ ] **Retro:** 52 characters in `font.json`: A to Z, 0 to 9, space and punctuation. Each is 5 × 7 pixels, and you can redraw them now
- [ ] **Toy:** draw your own, or choose one that you have the right to include. It currently depends on which fonts the player's computer has

### 7. Screens

The simplest way is to sketch each screen on a 960 × 720 page, on paper or in any drawing program. Claude can then move everything to match your sketch, so the design is yours and only the code isn't.

**Shared pieces, for each look**

- [ ] Panels, buttons (normal and greyed out) and hover boxes
- [ ] Shop card and its coloured corners
- [ ] Map level (one colour, two colours, boss, beaten, locked), the paths between them, the tick, the goal flag, and the final boss's crown

**Screens**

- [ ] Title
- [ ] Choose your mode
- [ ] Choose a challenge
- [ ] Map
- [ ] Level preview
- [ ] Shop, with the deposit box and hidden cards of Challenge E
- [ ] Combat, with its top bar
- [ ] Paused
- [ ] Win, life lost and You Lose
- [ ] Victory, with its confetti
- [ ] Past Saves, and the details of one
- [ ] Delete confirmation
- [ ] Options
- [ ] Controls
- [ ] Mastery, with its page for converting points
- [ ] Tutorial hints, and the page at the end

**Outside the game**

- [ ] A window icon. There isn't one, so it shows pygame's own

### 8. Sounds

22 effects, all made from sums in `audio.py`. Record them, or make them in a sound program. Put an x in the first column when one is done.

| Done | Name      | When it plays                                                                   |
| ---- | --------- | ------------------------------------------------------------------------------- |
|      | `shoot`   | A bullet or Big Bullet is fired                                                 |
|      | `hit`     | A bullet hits something                                                         |
|      | `click`   | Buttons, and small warnings such as a Sniper taking aim or a mine going off     |
|      | `place`   | A bomb, mine, wall, decoy or portal is placed                                   |
|      | `blast`   | A bomb explodes, or Wildfire spreads                                            |
|      | `barrel`  | A barrel or sea mine explodes                                                   |
|      | `shell`   | A Mortar shell lands                                                            |
|      | `launch`  | The Mortar fires                                                                |
|      | `death`   | A tank is destroyed                                                             |
|      | `track`   | Tanks moving                                                                    |
|      | `engine`  | Planes moving                                                                   |
|      | `wash`    | Ships moving                                                                    |
|      | `rails`   | Trains moving                                                                   |
|      | `carriage`| A train loses a carriage                                                        |
|      | `jump`    | Jumping, portals, Wrap Around, coming up from a Tunnel, and leaving a whirlpool |
|      | `whirl`   | A ship enters a whirlpool                                                       |
|      | `floe`    | Ice breaks                                                                      |
|      | `crumble` | A wall is smashed                                                               |
|      | `slam`    | The Ram crashes, a wall is pushed, Earthquake, Tunnel, and shock waves          |
|      | `warn`    | The Ram is about to charge                                                      |
|      | `zap`     | Lightning strikes                                                               |
|      | `rewind`  | Rewind is used                                                                  |

### 9. Music

Four looping tunes. You could write new notes in the lists at the top of `audio.py` now, or make them in a music program once the game can load files.

- [ ] Menus, map and Shop (now 24 seconds long)
- [ ] Combat (18 seconds)
- [ ] Bosses (15 seconds)
- [ ] Victory screen (8 seconds)

### 10. Designed levels

Players see these as wall patterns, so they count as content.

- [ ] The 8 drawings in `layouts.txt`: Four rooms, Fortress, Corridors, Ring, Two halves, Pillars, Maze and Open field. You can edit these now
- [ ] The 4 arenas in `arenas.txt`, one for each final boss. You can edit these now
- [ ] The 3 tutorial levels, at the top of `tutorial.py`

### Suggested order

1. **Decide on one look or two**, as it changes the size of everything after it.
2. **Words, colours, layouts and the Retro font and sprites.** They need no new code, so you can start straight away.
3. **Ask Claude for the code jobs above**, so that you can add pictures and sounds one at a time and see each in the game.
4. **Sounds**, as 22 short recordings change how the game feels quickly.
5. **Tanks, planes, ships and trains**, then tiles and objects. Do the normal tank, wall and floor first, to settle on a style before drawing the rest.
6. **Screens**, once you have your own colours, font and panels to design with.
7. **Effects and music.**

From then on, anything new that Claude adds should come with plain placeholder art and text, and be added to this list.

## History

| Date             | Overall | What changed                                                                                                        |
| ---------------- | ------- | ------------------------------------------------------------------------------------------------------------------- |
| First review     | 35–40%  | 98 upgrades, the map, Shop, saves and Past Saves                                                                    |
| 27 December 2026 | 50%     | Bosses, themed levels, impact effects, tutorial, options, more music, Planes and Ships modes, better enemy movement |
| 27 December 2026 | 50–55%  | First balance pass, and Mastery that carries over between runs                                                      |
| 27 December 2026 | 55%     | Four level goals, and an option for enemies to share upgrades                                                       |
| 27 December 2026 | 55%     | Eight wall layouts, which take level variety from 60% to 70%                                                        |
| 27 December 2026 | 55%     | Separate Mastery for each mode, and a simpler start menu                                                            |
| 28 December 2026 | 55–60%  | Four special types of enemy, which take enemies from 40% to 60%                                                     |
| 28 December 2026 | 60%     | Trains mode, and a final boss with its own arena at Position 12                                                    |
| 28 December 2026 | 60%     | A victory screen for beating the final boss, and victories in Past Saves                                            |
| 28 December 2026 | 60%     | First balance changes from human testing: bombs, armor, re-rolls, Hold, achievements, the Heavy and the Ram |
| 30 December 2026 | 60–65%  | Challenge Levels A to F in every mode, each with its own Mastery |

## Updating this file

After a significant change, update the date, the affected rows, the list of what's missing and the overall figure, then add a line to the history. Leave the _First review_ column as it is. Small fixes and number changes don't need an entry.

When something new is added that players can see, read or hear, add it to the checklist in _Making everything players see and hear yourself_.
