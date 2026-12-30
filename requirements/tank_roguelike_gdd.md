# Tank Roguelike --- Game Design Document

> **Status:** Initial draft  
> **Purpose:** Working document for defining the game's structure, mechanics and content. Details that have not yet been decided are marked **TBD**.

## 1. Game Overview

Heavily based on _Wii Tanks_ for its core gameplay loop, the player will progress through increasingly difficult random maps of enemy tanks, earning rewards after each round to upgrade their tank

It should be easy to pick up and enable a variety of specific strategies without causing the player to become too powerful to beat, with the game continuing to increase in difficulty until the player loses.

## 2. Core Gameplay Loop

Each round is made up of three stages:

1. **Map:** Choose which level to visit
2. **Shop and preparation:** Using the gold earned, the player can choose upgrades to their tank
3. **Combat:** The player does a _Wii Tanks_ style round with the map and tanks previewed

The player repeats this loop as they progress through the run until they lose.

## 3. Round Stages

### 3.1 Map

The map is an endless radial tree of randomly generated levels, with each of the 4 starting branches out focusing on a specific category of upgrades the enemies get

- Before the player selects the level, they can see a preview of the map and the tanks they will face. Hovering over a tank shows a tooltip explaining each of its upgrades
- The player can go to any level that they can see (including those they have beaten), where after beating certain levels the next in the tree are revealed
- The branches can merge into each other, where a level is only revealed once all of its prerequisites are completed
    - A merge with only some of its prerequisites completed is shown as a locked marker, without a preview
- Around 2 in 3 levels lead to two more levels and the rest lead to one, with around 1 in 10 levels being a merge of two neighbouring branches. There are at most _6P_ levels at Position _P_, so forks become rarer once this limit is reached (from around Position 5). All three values are defined in settings.json
- A merged level has the categories of both branches. Each path out of it carries on with one of its categories
- The Shop phase is skipped when replaying a level that has been beaten
- The player can go back to the preview from the Shop to check the enemies again. From there they can only return to the same Shop, not to the Map
- Hovering over an owned upgrade in the Shop shows a tooltip explaining it
- Some levels are "boss" levels with at least one tank that is particularly powerful
- The player starts each run with 3 gold, which does not count towards _T_ or total gold earned
- The starting level is always a basic level with tanks with no upgrades and the Shop phase before going into it is skipped

The number of spaces you have to move from a given level to the starting level is referred to as the level's _Position_ - the _Position_ of the first level is 0. If there are two or more paths to the starting level, the _Position_ is the higher value.

The size of each level is calculated as _S + ⌊P/3⌋ x 0.1S_, where _S_ is the size of the starting level and _P_ is the level's _Position_.

Levels will be made up of walls (each wall tile is 41% bigger than the standard tank) arranged in such a way that every open square can get to every other. 75% of levels after the first use a wall layout (see below). The rest use random walls, placed with the following algorithm (where _N_ is the number of tanks minus 1):

1. Wall placed
    - Game calculates if a tank can go from every open place to every other
    - If yes and if number of walls is less than _N_, repeat this step
    - If yes and if number of walls is at least _N_, go to step 2
    - If no, revert the last wall and stop
2. 15% chance to stop, or 5% if the level's _Position_ is _2N + 1_, where _N_ is a positive integer (3, 5, 7, etc.), so these levels have more walls
3. Wall 2 placed
    - Game calculates if a tank can go from every open place to every other
    - If yes, same chance to stop as step 2, otherwise repeat this step
    - If not, revert the last wall and stop

#### Wall layouts

There are eight hand-drawn layouts in layouts.txt: Four rooms, Fortress, Corridors, Ring, Two halves, Pillars, Maze and Open field.

- Each layout has the paths that favour it, and the first _Position_ it can appear at. A level is 3 times more likely to get a layout its path favours, but can get any of them
- The drawing is stretched to the level's size, and flipped left to right and top to bottom at random
- Some tiles are only walls half of the time, and 1 to 3 random walls are added on top (2 to 6 at _Positions_ 3, 5, 7, etc.), so a layout is never quite the same twice
- Boss levels and levels with a goal use them too
- Scout's new walls can change the layout

#### Path features

Each category's levels have their own feature and colours, so the path the player is on is always clear. The start level has neither. Amounts, rules and colours are all in terrain.json, and the features are the same in the preview and on every attempt.

- **Speed, ice:** the player slides on it, and every tank moves 25% faster on it. Enemies don't slide
- **Defence, water:** tanks can't drive through it, but bullets fly over it. Jumping, tunnelling and similar moves can cross it
- **Attack, explosive barrels:** they explode when hit, destroying any tank within 1.6 tiles and setting off other barrels. They stop tanks and bullets until then
    - An enemy that can't hit its target shoots a barrel beside it, unless one of its own side is close to that barrel
- **Utility, jump pads:** launch any tank up to 3.5 tiles the way it is driving, over walls and bullets. Nothing happens if there is nowhere to land

There is a little more of each feature as _Position_ goes up, to a limit. Merged levels have both features, with 60% of the usual amount of each, and each half of the level has one path's colours. Water and barrels never cut off part of a level, and barrels are never within 2 tiles of where a tank starts.

### 3.2 Shop and Preparation

Using gold earned in each fight, the player can choose upgrades for their tank to take into the next fight, with the player starting as a tank a fair amount weaker than the tank from _Wii Tanks_.

The shop will have 6 upgrades visible at any one time, split into three in Row 1 and three in Row 2. Each upgrade will have one or more categories assigned to it (with categories _Speed_, _Attack_, _Defence_ and _Utility_), where the category is visible to the player as a specific colour for the fill on the upgrade (split diagonally across the middle if it is for two categories, it cannot be for more than two).

- Row 1 will have two stages:
    - Initially there will be three Basic upgrades that always appear with very fundamental mechanics for a roguelike
    - As these are bought, the next shop will instead generate a random upgrade in its place where the skill is based on those the player has already bought
        - Each slot will be picked individually and can contain duplicates, where the % chance an upgrade from Category A shows up is calculated as _(Number of Category A upgrades taken) / (Number of upgrades taken)_ - so if you continue taking Category A skills, you will get more shown to you
        - If no non-Basic upgrades have been taken, it's entirely random
- Row 2 will always have random non-Basic upgrades, provided they are not duplicates of those in Row 1 (which will be generated first) or other upgrades within the row

Category colours are rgb values as such:

- Speed - 14, 226, 237
- Attack - 242, 5, 13
- Defence - 28, 230, 91
- Utility - 184, 112, 52

A re-roll mechanic will be one of the basic upgrades, although once a slot has been bought it will not be re-rolled (so if the player picks the second slot in row 1, a re-roll will keep that slot as greyed out, effectively limiting the player to max 6 upgrades per Shop).

The Shop also has a free **Hold** button, which keeps the rest of the Shop for the next one. It can be cancelled until the player leaves, and a Shop that was held can't be held again.

If a player dies in Combat, they go straight to the preview of the level they lost, then to Combat, skipping the Map and Shop stages. They can't visit any other level until they beat it.

### 3.3.1 Combat - Basics

Using the randomized map and tanks previewed when picking the level, the player will aim to destroy each enemy tank without being destroyed themselves. All of the following assumes no upgrades, with upgrades possibly changing some of these factors

- A single shot will kill either the enemy or the player
    - If the player dies, they lose one of their 3 lives and must retry the level, with all tanks
- Each enemy tank has its own colour, in a fixed order (first red, second yellow, etc.) unrelated to its upgrades, so the player can match it to the preview
    - Tanks created by upgrades (Friendly and Splitting) don't use these: they are always lime for enemies and light blue for the player's side

Bombs explode after 6 seconds of being placed, flashing for the last 2 seconds

### 3.3.1.1 Combat - Level Goals

Normally a level is won by destroying every enemy. Each level that isn't the first or a boss level has a 35% chance of a different goal, which depends on its category. A level with two categories picks one of their goals at random. P is the level's Position.

| Category | Goal | How it is won | How it scales |
|---|---|---|---|
| Attack | Protect the base | The base is still standing after X seconds | X = 15 + P, up to 45. The base takes 9 + P/2 hits. For ships, which fire two bullets, it takes 2 x (8 + P/2) + 1 |
| Defence | Destroy the command post | It is destroyed | It takes 7 + P/2 hits, up to 14 |
| Speed | Survive | Y seconds pass | Y = 20 + P, up to 45 |
| Utility | Collect the gears | Every gear is picked up by touching it | 3 + 0.3P gears, up to 8 |

- These levels have 1 more enemy than usual
- Protect and Survive are also won by destroying every enemy. The other two aren't, but don't need any enemy to be destroyed
- If the base is destroyed, the player loses a life, as if they had been destroyed
- The base and command post never move, block tanks but not bullets, and can't be damaged by their own side
- Half of the enemies go for the base, or stay near the command post. Rushers and Heavies are the first to go for the base, and Heavies the first to guard. Snipers and Supports never do either
- On Survive levels no enemy patrols a set path, as the player could just stay away from it. They move towards the player or roam
- On Protect levels, one end of every patrol has a clear line of sight to the base. If a new wall cuts the patrol, the enemy picks another that does
- Every enemy in the level pays gold, even if it was left standing. Past Saves only count the ones that were destroyed
- The goal is fixed when the level is revealed. The map shows a flag on these levels, and the goal is named there, in the preview and during combat

settings.json turns goals on or off and sets the chance and the extra enemies. Everything else is in goals.json, where each goal can also be turned off.

### 3.3.2 Combat - Enemy AI

Basic enemies, which are most of them, will be defined by these main parameters, where the player is not told what these are but can view during the combat

- At the start of the round each enemy tank will pick a random shoot pattern
    - Shoots where the player currently is
    - Shoots where the player will be once the bullet gets there if the player continues on their current course
    - Shoots in the middle of the two
- At the start of the round each enemy tank will pick a random movement pattern
    - Moves towards the player except when less than 2 tiles away (if it moves to within 2 tiles of the player it roams for 3 seconds)
    - Roams: picks a random spot 3 to 8 tiles away, goes there, then picks another, preferring not to turn straight round
    - Picks a random path and moves up and down that path the entire way (the path is not visible to the player)

For each movement style, enemies take the straightest clear route, cutting corners where there is room, not going tile by tile. They will avoid bombs and move away if they get too close. If an enemy tank runs into another, both move randomly for 2 seconds.

#### Enemy types

Some enemies are one of four special types, which move and shoot in their own way in all three modes. Each has its own shape, on top of its usual colour:

- **Sniper** (from Position 2): keeps at least 5 tiles away. A red line shows its aim for 1 second, then it fires one bullet at 200% speed. The line stops following the player for the last 0.35 seconds, so they can dodge by changing direction
- **Rusher** (from Position 2): 10% smaller and 45% faster. It heads straight for the player and only shoots within 4 tiles, but reloads faster
- **Heavy** (from Position 5): 15% larger and 45% slower. A steel plate in front of its gun stops every bullet. Its gun turns slowly, so the player can get round the side, bounce a shot in from behind, or use bombs, which ignore the plate
- **Support** (from Position 4): stays near other enemies and rarely shoots. Every 5 seconds it gives one within 4 tiles a shield that stops one hit, up to 2 at once. Its shields vanish when it is destroyed, and it shoots normally once no other enemies are left

How they are picked (Challenge B changes the first Position of the Heavy and the 40%, see 6.2):

- At most 40% of the enemies in a level have a special type, rounded down. Levels with only 2 enemies have none. The final boss's level is the exception, as it has one of each (see 3.3.5)
- Each of those places has a 75% chance of being used, and there is at most 1 Heavy, 1 Support, 2 Snipers and 2 Rushers in a level
- Types are fixed when the level is revealed. They are named on the map and in the preview, where hovering over an enemy explains its type
- They cost none of _T_, and pay the same gold as any other enemy. Bosses never have a type, nor do tanks created by upgrades
- They use the same upgrades as the other enemies. If one of those doesn't suit a type in the level (its _not_for_ in upgrades.json), it isn't picked for that level

Their numbers, chances and the 40% are in enemies.json, which can also turn types off.

### 3.3.3 Combat - Rewards

After each round the player gets coins to spend in the Shop. They get the sum of the following rewards, displayed to the player in separate rows:

1. 1 gold per level
2. 1 gold per enemy tank
3. 1 additional gold per enemy boss tank
4. Any gold from upgrades
5. 1 to 3 gold per achievement, with harder ones paying more (shown in one _Achievements_ row). The Achievements Basic upgrade unlocks the first group of 3, and each More Achievements unlocks the next group

If a player loses a round, they get no rewards and replaying the round starts from new (all enemy tanks return). If a player replays a round they have previously beaten, they can only get rewards from new achievements

### 3.3.4 Combat - Enemy Scaling

The number of **enemy** tanks in a level is calculated as _⌊P/3⌋ + 2_, where P is the level's Position. _For example, for positions 0, 1, 2 you have two enemy tanks, and 3, 4, 5 you have 3._ When P is greater than 0 and divisible by 4, one of the tanks becomes a _Boss_ tank.

Enemy tanks are the base tank + random upgrades defined by:

- Each enemy tank get random upgrades assigned until the cost exceeds the total gold the player has earned from rewards (1) to (3) (call it _T_) at the point the level is revealed, then the last upgrade applied is removed
    - With _enemies_share_upgrades_ on in settings.json, this is only done once per level, and every enemy tank except a boss gets the same upgrades. This gives the player less to remember. The preview then lists them once
    - Boss tanks are 20% larger and do the same as regular tanks except using _1.5T_, rather than _T_
    - Every boss takes 2 more hits than a normal tank, on top of any armor, and is one of the four kinds in 3.3.5
- When picking random upgrades, each has a _0.5^C_ chance to be an entirely random upgrade (where _C_ is the number of categories associated with the Level), and the remaining chance is for the upgrade to be a random one under one of the categories of the level
    - Within each of these, some upgrades will have a higher weighting to be picked at least once
    - There will also be some upgrades not applicable to enemies (ie any changes to the Shop, rewards, or lives of the player's tank) and some only applicable to enemies
    - Upgrades with two categories are calculated as two separate upgrades within this random assignment (so if a level has the same two categories as an upgrade, that upgrade is twice as likely to be applied)

### 3.3.5 Combat - Bosses

Each boss level has one of these four bosses, picked at random when the level is revealed. The boss is named on the map and in the preview, and it still moves, shoots and uses its upgrades like any other enemy. The numbers are defined in bosses.json, and the extra hits in settings.json.

- **Minelayer:** drops a mine every 2.5 seconds, with up to 6 at once
    - A mine is ready after 1 second, and goes off half a second after one of the player's tanks comes within 0.9 tiles
    - Shooting a mine sets it off at once. The blast can hurt any tank, including the Minelayer
- **Mortar:** lobs 2 shells over the walls every 4.5 seconds, one at the nearest of the player's tanks and one near it
    - Red circles show where they will land, 1.5 seconds before they do. Walls don't block them, but a shield does, and they can hurt other enemies
- **Ram:** when it has a clear line to a target, it shows its path for 0.8 seconds, then charges at 4 times its speed
    - It destroys what it hits, and smashes any wall in its way except the edges of the level. Either way it is then stunned for 1.2 seconds, and it can charge again 3 seconds after that. A shield stops it
- **Mother Tank:** starts larger than other bosses and shrinks with every hit. Each hit knocks a small basic tank loose, and 2 more appear when it is destroyed
    - The small tanks must be destroyed to win but give no gold

#### Final boss

Every level at Position 12 has a final boss, in every mode. It is one of the four bosses above, picked at random, but stronger:

- **Its own arena**, drawn by hand for that boss in arenas.txt, with 50% more floor than a normal level at Position 12. Arenas aren't flipped, and get no random walls
- **Its own upgrades**, always the same ones for that boss. Any that aren't for the current mode are left out
- **An extra effect** on top of its usual attack:

|Boss|Final version|Extra effect|
|:--|:--|:--|
|Minelayer|Mine King|Its mines creep towards the player's tanks when they are within 4 tiles|
|Mortar|Siege Mortar|Its shells leave fire behind for 3 seconds. It hurts each tank at most once a second|
|Ram|Iron Ram|Each crash throws out 10 bullets in a ring|
|Mother Tank|Grand Mother Tank|Calls in a small tank every 9 seconds, with up to 3 at once|

A crown marks these levels on the map. The first time a run beats one, it becomes a victory: a victory screen shows how the run went, what the level paid and anything it unlocked, with its own tune. From there the player can:

- **Carry on:** the map continues as normal. If the run is lost later, it still counts as a victory
- **Finish run:** ends the run, after asking, and moves it to Past Saves. The map has the same button from then on

Beating another final boss in the same run shows the normal win screen. Position 12 levels that were revealed before the final boss was added keep their normal boss.

A final boss's level also has one each of the Sniper, Rusher, Heavy and Support. This is the one exception to the 40% limit on special enemies, which other boss levels still follow. The final boss, its Position and the arena size can be changed in finals.json.

## 4. Starting Tanks

Player and enemy tanks should have the same basic layout, with upgrades providing any extra abilities:

- 2 bullets and one bomb on the field for each tank at any one time
- The player's base reload time (delay between shots) is 0.6 seconds
- Bullets are destroyed when they hit an obstacle, bullet or tank
- Bullets deal 1 damage to a tank when they hit it (include the tank that fired it)
- Enemy tanks only fire towards the enemy and do not use walls (but can see them so don't fire at a wall if the player is the other side of it, unless it is a temporary wall that bullets can destroy)
- A base tank has 1 defense and dies to one bullet
- RMB fires a small bomb in front that can destroy tanks but not obstacles - enemy tanks don't have bombs
- Speed is 100% (to be defined during playtesting)
- The player starts with 3 lives, after losing the last life they lose

### 4.1 Planes mode

A second mode, identical to the main one except that the player and all enemies fly 1930s biplanes instead of driving tanks:

- The player chooses between two kinds of controls in Options, and can change them while paused. Aiming is still with the mouse, and the plane hovers when it isn't told to move
    - **Quick bank** (the default): W, A, S and D pick the way to fly, and the plane quickly curves round to it
    - **Side-slip:** W flies the way the plane is facing, A turns it left, D turns it right, and Q and E slide it left and right without turning. S does nothing
- Planes start with 150% speed and 125% bullet speed, enemies included
- Planes aren't affected by ice or water. Everything else, including walls, works as it does for tanks
- Speed levels have **wind** as well as ice: straight lanes across the level that push any plane along at 40% of a plane's starting speed. Arrows show which way. It doesn't push bullets or bombs, and the player never starts in it
- Defence levels have **clouds** as well as water. A plane inside one is hidden until it shoots (for 1 second) or a plane from the other side comes within 2 tiles
    - Enemies can't aim at or chase a hidden plane, and the player can't see hidden enemies. The player's own side looks see-through while hidden
    - Clouds don't stop bullets, so a hidden plane can still be hit
- Everything on screen that mentions tanks mentions planes instead, including all upgrades
- Each upgrade says in upgrades.json which modes it is in. Oil Trail is only for tanks
- Bulldozer works when the plane faces a wall to within 30 degrees, as it is rarely exactly straight

It is unlocked as soon as the player has beaten a boss from each category in one tank run (a merged level counts for both of its categories). Until then, the _You lose_ screen hints at this and shows which categories' bosses were beaten. There is also a button on the _Choose your mode_ page that unlocks it straight away. Once unlocked it stays unlocked.

The numbers and words are in planes.json.

### 4.2 Ships mode

A third mode where everyone sails a ship. It works like the main one except:

- Land and water swap places. The floor is sea, and what is water for tanks is land, which stops ships but not bullets
- Ships are 150% of the length and 50% of the width of a tank, and move at 75% of the speed. They steer like Quick bank planes: W, A, S and D pick the way to sail, and the ship curves round to it
- Ships have a gun at the back and one at the front, which fire together in the same direction. The mouse aims at the middle of the two shots
    - A ship can have 2 bullets, one for each gun, and can only shoot when both can be fired. Everything that gives more bullets gives 2 for every 1 a tank gets
    - The two bullets count as one shot for Sniper. They don't hit each other
    - Enemies line up one gun at a time, as both shots could otherwise pass either side of a ship that is facing them
- Every ship takes 2 hits, after any armor, and smokes once it has taken one. The player's damage lasts between levels until it is repaired in the Shop for 1G a hit, or they lose a life. Two bullets hitting side-on are two hits
- The sea is the same blue on every path. The walls, border and background still have the path's colours
- Level features change:
    - **Ice** (Speed) blocks ships but not bullets. It cracks when a ship pushes into it and breaks on the second push. Ice doesn't count as blocking the way when a level is made, and enemies break through it too
    - **Land** (Defence) is as above
    - **Sea mines** (Attack) work like explosive barrels, but also go off when a ship touches them
    - **Whirlpools** (Utility) spin any ship that enters for 0.5 seconds, then throw it up to 2.5 tiles in a random direction. It can't act until it stops, but it can be hit. They count as walls when checking that the whole level can be reached, and enemies steer around them
- Jump, Extra Springs, Heavy Landing, Grapple, Bulldozer, Extra Fuel and Oil Trail aren't in this mode. Tunnel becomes Dive, Extra Shovels becomes Extra Oxygen and Earthquake becomes Tidal Wave
- Everything on screen that mentions tanks mentions ships instead

It is unlocked in the same way as Planes, but in one plane run. The _You lose_ screen hints at this, and there is a button on the _Choose your mode_ page that unlocks it straight away. The numbers and words are in ships.json, and the level features are in the "ships" parts of terrain.json.

### 4.3 Trains mode

A fourth mode where everyone drives a train. It works like the main one except:

- Trains are always moving, along rails through the middle of the tiles. W, A, S and D ask for a turn, which happens at the next tile. Holding the opposite way brakes to 45% of the speed. A train can't stop, but waits up to 1.5 seconds at the start of a level for the player to press something
- When the way ahead is blocked, the train turns by itself, towards where the player is aiming if it can. In a dead end, or when stuck behind another train, the engine changes ends and goes back the way it came
- The player starts with an engine and 2 carriages, which follow the engine's path. Enemies and Friendly trains (on either side) have 1 carriage, and bosses have 2. Decoys, and the small trains from Splitting and the Mother Tank, are only an engine. Only the engine has a gun
    - A hit anywhere on the train removes the last carriage, after any armor. With no carriages left, the next hit destroys the engine
    - **Each lost carriage makes the train 25% faster**. The player's lost carriages stay lost between levels until they are bought back in the Shop for 1G each, or they lose a life. Staying short and fast is meant to be a real choice
    - Trains can't drive through each other's carriages. A train's own carriages don't block it or its own shots, unless the shot has bounced
- Trains move at 95% of a tank's speed before losing any carriages
- Level features change:
    - **Boost rails** (Speed) make any train on them 40% faster
    - **Water** (Defence) has a bridge across each patch that can take one. Bullets fly over it
    - **Fuel wagons** (Attack) explode like barrels, with a slightly larger blast
    - **Tunnels** (Utility) come in pairs with matching colours. The player comes out of the other end, one carriage at a time. Enemies don't use them, and they count as walls when checking that the whole level can be reached
- Jump, Extra Springs, Heavy Landing, Grapple, Bulldozer, Extra Fuel, Oil Trail and Drift aren't in this mode. Tunnel becomes Underground, so it isn't confused with the tunnels in Utility levels
- Everything on screen that mentions tanks mentions trains instead

It is unlocked by beating a final boss in any other mode. Its card on the _Choose your mode_ page says how, but not what it unlocks, and has a button that unlocks it straight away. The numbers and words are in trains.json, and the level features are in the "trains" parts of terrain.json.

### 5. Basic Combat Controls

- LMB - shoot a bullet
- RMB - shoot a bomb
- WASD - move
- Mouse movement - aiming
- Esc - pauses the game

Other controls may be unlocked by upgrades, in which case the control is displayed to the player. Upgrades may also change what LMB and RMB do, but the player cannot change this themselves.

### 6. UI

UI will be fairly simple and the tanks will be a very simple design, stylised very lightly on _Wii Tanks_, but not enough that it just looks like _Wii Tanks_.

The visual style is _Retro pixel_. A second style, _Toy box_, was archived on 30 December 2026.

_New run_ is a large button across the start menu. It opens the _Choose your mode_ page, with a card for each of Tanks, Planes, Ships and Trains. A locked mode's card shows only a question mark and how to unlock it, not its name or icons. The text is the same for Planes and Ships, "Beat a boss from every path in one ... run", with _tank_ for Planes and _plane_ for Ships (or _???_ until Planes is unlocked). For Trains it is "Beat the final boss at Position 12 in any mode".

The row of buttons below it has:

- **Past Saves:** the runs the player has lost, or finished after beating a final boss
- **Tutorial:** three small levels that teach moving and shooting, bombs, and fighting an enemy that shoots back, then a page about how a run works. Losing restarts that level, and nothing is saved
- **Controls:** every control, including those unlocked by upgrades
- **Mastery:** see 6.1
- **Options:** music volume, sound volume, music on or off, screen shake on or off, fullscreen, and plane controls once planes are unlocked. These are remembered

Controls and Options can also be opened while the game is paused.

The wording of the screens, tutorial and messages is in text.json. Upgrades, achievements, goals, bosses, level features and modes have theirs in their own files.

#### Impact effects

Explosions, destroyed tanks and broken walls shake the screen and throw out debris, and the game holds still for a split second when a tank is destroyed (longer for a boss or the player). Tanks leave track marks. None of this changes the rules or the player's aim. The strengths are in effects.json.

### 6.1 Mastery

Mastery is earned in a run but kept between runs, so losing or deleting a run never takes it away. It is kept in mastery.json, beside the saves.

- **Earning:** the first time the player beats a boss level in a run, they get 1 Mastery for each of the level's categories, so a merged level gives 1 of both. Replays give nothing
- **Separate for each mode:** Tanks, Planes, Ships and Trains each have their own points and upgrades. Points go to the mode of the run they were earned in, and only runs in that mode start with what they buy. Buttons at the top of the Mastery screen switch between the unlocked modes
- **Spending:** the Mastery screen on the start menu sells upgrades for the player's starting tank, plane, ship or train. 1 Mastery is worth 1 gold, and each copy of a repeatable upgrade costs 1 more than the last, as in the Shop
- **Two categories:** the player chooses how much of each category's Mastery to pay, with at least 1 of each. The list shows the split, such as 3 + 1, with each number underlined in its category's colour, and a bought upgrade says how much of each a refund gives back
- **Refunds:** an upgrade can be refunded at any time for exactly the points that were paid for it, unless another one the player has requires it
- **What can be bought:** any upgrade the player can use in that mode, except the Basic ones (Re-roll, Achievements and Barter) and any that require those. Basic upgrades have no category to pay from. An upgrade's requirements must be bought with Mastery first

Every new run starts with the upgrades bought for its mode. In a run:

- They count as owned, so the next copy in the Shop costs more
- They can't be sold for gold
- Tank Armor and Friendly tanks can still be lost, but come back at the start of the next run
- Buying or refunding only affects new runs, not ones in progress

### 6.2 Challenge Levels

After choosing a mode, the player picks a Challenge Level for the run. Each one changes something different about the game, and keeps every change before it, so D has the changes from B, C and D.

- **A:** the normal game
- **B:** the Heavy can appear from Position 2 instead of 5, and up to 60% of a level's enemies can have a special type instead of 40%
- **C:** enemies have 3G more to spend on upgrades. The first level's enemies still have none
- **D:** the three Basic upgrades cost 1G more, and so does each re-roll the player pays for. A free re-roll stays free
- **E:** each Shop's upgrades are hidden until the player pays a 2G deposit. It comes off the first upgrade they buy there, with no change given, and is lost if they buy none. Repairs, selling and going to Combat don't need it, but re-rolling and holding do. A Shop that was held needs a new deposit
- **F:** a level that would have X enemies, counting any boss, starts with X - 1 extra basic ones. They have no upgrades or special type, pay no gold, aren't counted in the run's totals, and have the colour of other extra tanks. They must be destroyed as well when the goal is to destroy every enemy

**Unlocking:** A is always open. Beating the final boss on one unlocks the next, for that mode only. Final bosses beaten before there were Challenge Levels count as A, if the run's save recorded them. A locked one says how to unlock it, but not what it changes.

**Mastery:** every Challenge Level of every mode has its own points and upgrades, all starting from 0, and a run only uses and earns its own. Points from before there were Challenge Levels belong to A. The letters on the Mastery screen switch between them.

**Converting:** the player can swap 1 unspent point of all four categories for 1 point of any category on the Challenge Level before or after it in the same mode, if it is unlocked. This can't be undone, although points can be converted back at the same rate.

The map shows the run's Challenge Level, and saved runs and Past Saves show its letter. The rules, their order and numbers are in challenges.json.

### 7. Sound

Four simple tunes loop during the game: a calm one for the menus, map and Shop, one for combat, a faster one for levels with a boss, and one for the victory screen. M turns music on or off

Bullets make little explosions sounds when they fire or hit something Clicking items in the menus, map or shop make little click sounds Bombs make the same click sound when they're placed Bombs make larger explosion sounds when they explode Tanks make larger explosion sounds when they are destroyed Tanks make little track movement while they move

### 7.1 What Destroyed the Player

After losing a life, and on the _You lose_ screen, the game names the enemy that destroyed the player, such as "Destroyed by a Sniper". It also says what it used if that wasn't a normal bullet: a Big Bullet, bomb, mine, mortar shell, fire, lightning, a charge, a pushed wall or a barrel. The player's own bullets, bombs and barrels are named too. If the level's base was destroyed, it names whoever destroyed the base.

The player's tank is shown on the left and the enemy on the right, in its own colour and shape, with how many upgrades each has. Hovering over either one lists the upgrades' names, each on its own line. If the player destroyed themself, only their own tank is shown.

### 8. Game Save

Progress is autosaved at the start of each Shop, when they win a level (including replays) or when they lose a life. If the player exits during Combat, the run goes back to the last autosave and no life is lost. The data is saved in an XML and can be picked up later if the player exits the game. The autosave is named using the time and date the round was started and when opening the game the player can load a save, delete a save, or start a new one.

Every screen has an X at the top right that closes the game, after asking. In Combat it is on the pause screen. Closing from the Map, preview or Shop saves first, so anything bought in the Shop is kept. If that save fails, the player is told and can close anyway.

If a player loses, they are kicked out, the save is put into a _Past Saves_ menu and cannot be loaded in future. This is done before the _You Lose_ menu is displayed, so exiting that menu loses the round immediately

A run that has beaten a final boss can also be finished by the player, which moves it to _Past Saves_ in the same way.

The _Past Saves_ menu shows each of these in a set of tiles, with a crown, a gold border and _Victory_ on those that beat a final boss, and clicking each tile opens information about:

- All upgrades the player still had at the end (not those sold or destroyed)
- The number of levels the player defeated
- The total gold earned by the player
- The total number of enemy tanks the player defeated
- The total number of boss tanks the player defeated
- The highest Level Position the player defeated
- Which final bosses the player defeated, if any
- The Challenge Level, if it wasn't A

Enemy and boss tanks are counted once per level, when it is first beaten. Tanks created by upgrades are not counted.

### 8.1 Records

A _Records_ page, opened from Past Saves, shows three records for each mode, and the Challenge Level each was set on if it wasn't A:

- **Deepest Position** beaten in one run, and **most gold** earned in one run. These are set when a run is lost or finished
- **Fastest victory**: the time spent in Combat before the first final boss of a run was beaten. The map, Shop and previews don't count. This is set on the victory screen

"New record!" shows on the _You lose_, victory or finished run screen when an earlier record is beaten. The first run in a mode has nothing to beat, so it only sets the record. Runs that use a test key can't set records. Records are kept in saves/records.json, and Position and gold started with the best of the existing Past Saves.

While a Save needs to contain information about the maps and tanks, a Past Save does not

## 9. Design Notes

This document describes the current concept rather than a final specification. New mechanics should be added here once their rules have been decided, while unresolved ideas should remain marked as **TBD** rather than being treated as implemented features.