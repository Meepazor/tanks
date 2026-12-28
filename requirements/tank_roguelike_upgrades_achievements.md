# Tank Roguelike --- Upgrades and Achievements

> **Status:** Initial draft  
> **Purpose:** Working document for defining the game's structure, mechanics and content. Details that have not yet been decided are marked **TBD**.

## 1. Achievements

Each round a player may earn achievements by playing in a certain way, each achievement giving 1 to 3 additional gold. Harder ones give more.

Below is a table of the possible achievements, which can only be earned once they have been unlocked. They come in groups of 3 that mix easy and hard ones. The Achievements upgrade unlocks group 1, and each More Achievements unlocks the next group:

|Achievement|Group|Gold|
|:--|---|---|
|Main Fire Only|1|1|
|Long Range|1|1|
|Sniper|1|2|
|Deflector|2|1|
|Speedrun|2|1|
|Broken Down|2|2|
|Friendly Enemy Fire|3|1|
|Very Close Quarters|3|1|
|Alternate Fire Only|3|2|
|Bank Shot Artist|4|2|
|Passive|4|3|
|Demolition Expert|4|3|

This is what each one requires:

|Achievement Name|Achievement Description|Internal Desc (what it actually requires)|
|:--|---|---|
|Sniper|Every shot hit an enemy|Clicks LMB at least once|
|Main Fire Only|Only used your main fire|Did not click RMB, clicks LMB at least once|
|Alternate Fire Only|Only used your alternate fire|Did not click LMB, clicks RMB at least once|
|Passive|Did not shoot a single time|Did not click LMB or RMB|
|Broken Down|Did not move|Did not click WASD|
|Speedrun|Completed a round in under 10 seconds, plus 2 for each Position|12 seconds at Position 1 and 28 at Position 9|
|Bank Shot Artist|Hit an enemy with a bullet that bounced off a wall||
|Deflector|Shot three or more enemy bullets||
|Friendly Enemy Fire|An enemy shot itself or another enemy||
|Demolition Expert|Destroyed an enemy with a bomb or barrel|Barrels only count if the player set them off|
|Very Close Quarters|Hit an enemy from close|Within the same radius as a bomb, when the damage hits the enemy rather than when you fire it|
|Long Range|Hit an enemy from very far away|Hit an enemy from X% away (defined in settings.json and as a % of the map size)|
|A player can see the achievements they've unlocked for the level.|||
|They can also see the achievements they have unlocked but not yet earned on the level, with what each one needs when they hover over them.|||

## 2. Upgrades

Below is a table of the possible upgrades:

|ID|Upgrade Name|Upgrade Description|Category|Cost|Requires|Limits|
|:--|:--|---|---|---|---|---|
|1|Re-roll|You can re-roll the Shop for {1}G|BF|3G||2|
|2|Achievements|Unlocks 3 achievements, which earn gold when you complete them. Harder ones pay more|BF|3G|||
|3|Barter|You can sell upgrades for {1}G|BF|3G||2|
|4|Faster Shots|Increase your bullet speed by {1}%|SR|3G||10|
|5|Faster Tank|Increase your tank speed by {1}%|SR|3G||10|
|6|Smaller Tank|Decrease your tank size by {1}%|DR|3G||4|
|7|Tank Armor|Take {1} additional hit before losing (does not refresh)|DR|4G||1|
|8|Front Shield|Press Space to raise a shield in front of where you're aiming for {1} seconds, once per round. Bullets bounce off the shield|D|5G|7|3|
|9|Full Shield|Press Space to raise a shield around your tank for {1} seconds, once per round. Bullets bounce off the shield|D|8G|8|3|
|10|Tank Bubble|You start each round with a shield that lasts {1} seconds and stays up when you shoot. Bullets bounce off it|D|8G|8|8|
|11|Friendly Fire Defence|Your bullets no longer destroy your tank, but can destroy your armor/shields.|D|6G|||
|12|Friendly Fire Immunity|Your bullets no longer destroy your tank, armor or shields|D|3G|11||
|13|Friendly Bomb Immunity|Your bombs no longer destroy your tank, armor or shields|D|6G|12||
|14|Temporary Wall|Instead of bombs your RMB button builds a wall up to {1} tiles long, once per round. Bullets and bombs destroy parts they hit|D|8G||6|
|15|Tank Engineering|You can shoot {1} additional temporary wall each round that dies when a bullet hits it|DR|3G|14|1|
|16|City Builder|Your temporary wall can only be destroyed by bombs|D|6G|14||
|17|Bigger Bombs|Your bombs are {1}% bigger and have a {2}% bigger radius|AR|4G||10, 10|
|19|City Destruction|Your bombs can destroy any wall|A|8G|17||
|20|More Bombs|You can deploy {1} additional bomb|AR|4G||1|
|21|Big Bullet|Instead of bombs your RMB button now shoots {1} slower, larger bullet per round|A|6G||1, 80, 150|
|22|Many Grand Bullets|You can shoot {1} additional Big Bullet each round|AR|4G|21|1|
|23|Bouncy Big Bullets|Your Big Bullets bounce off walls {1} time|A|7G|21|1|
|24|Bouncy Bullets|Your bullets bounce off walls {1} additional time|AR|2G||1|
|25|Rubber Bullets|Your bullets bounce off walls {1} additional times. Once they bounce, they can't hurt you or use up your bullet limit|AS|6G|24|2|
|26|More Bullets|You can have {1} additional bullet|AR|3G||1|
|27|Bullet Hell|You can have {1} additional bullets|A|10G|26|4|
|28|Ghost Bullets|Your bullets only bounce off the edges and go through other walls|AF|8G|24||
|29|Splitting|When you die, split into {1} basic tanks|UDE|10G||2|
|30|Power Up|When you shoot an ally for the first time each round, give that ally +{1}% movement and bullet speed|USE|8G||20|
|31|Bank Shots|You can calculate using shots that hit walls|UAE|5G|24||
|32|Money Money Money|At the end of each round, earn {1}G|UFR|5G||1|
|33|Interesting|At the end of each round, earn {1}G per {2}G you started with, up to {3}G|UF|5G||1, 4, 3|
|34|Cheaper Re-rolls|Your re-rolls cost {1}G|UF|3G|1|1|
|36|Free Re-rolls|You get {1} additional {2}G re-roll|UFR|3G|34|1, 0|
|37|Scraps|Enemy tanks leave scraps when destroyed - run over them to get {1}G|UF|6G||0.5|
|38|Friendly|You get {1} additional basic friendly tank|UR|2G (4G for enemies)||1|
|39|Better Friendlies|Your friendly tanks start with Faster Shots, Faster Tank and Tank Armor|U|5G|38||
|40|Bombertank|You now have {1} bomb on the field at any one time|UE|2G||1|
|41|Quick Reload|Decrease your reload time by {1}%|SAR|2G||10|
|42|Dash|Press shift once per round to move {1}x as fast for {2} seconds|S|4G||2, 3|
|43|Longer Dash|Your dash lasts {1} extra second|SR|3G|42|1|
|44|Short Fuse|Your bombs explode {1} seconds sooner|SA|4G||2|
|46|Momentum|For the first {1} seconds after a kill you move {2}x as fast|S|5G||2, 1.5|
|47|Extra Life|Get {1} additional life|DFR|8G||1|
|48|Laser Sight|Shows your shots' paths, including bounces|UF|8G|||
|50|Jump|Press Shift once per round to leap {1} tiles the way you're moving, over walls, bombs and bullets|S|5G||2, 0.45|
|51|Extra Springs|You can jump {1} additional time each round|SR|3G|50|1|
|52|Heavy Landing|Landing a jump destroys nearby bullets and stuns nearby enemies for {1} second|SA|5G|50|1, 1.5|
|53|Grapple|Press Shift once per round to pull yourself quickly to the wall you're aiming at|SF|4G||900|
|54|Wrap Around|Drive off one edge of the level to appear at the opposite edge|SF|6G||0.15|
|55|Oil Trail|You leave a trail of oil that lasts {1} seconds. Enemies driving over it move at {2}% speed|SU|5G||3, 50|
|56|Reactive Armor|When your armor takes a hit, nearby bullets are destroyed and you can't be hurt for {1} second|D|5G|7|1, 1.5|
|57|Decoy|Instead of bombs your RMB button now places a fake tank that enemies shoot at until it's hit, once per round|DF|5G|||
|58|Remote Detonator|When you have no bombs left to place, RMB explodes your oldest one|AF|4G|||
|59|Bounty|One enemy is marked in gold each round. If it's the first one destroyed, earn {1}G|UF|4G||2|
|60|Long Throw|Your bombs are placed {1}% further away from you|AR|3G||10|
|61|Fire Bullet|The first instance of armor your bullet hits does not destroy the bullet|A|5G||1|
|62|Melting Point|Your Fire Bullets go through {1} additional instance of armor|AR|4G|61|1|
|63|Burn Through|Your Fire Bullets destroy shields instead of bouncing off them|A|5G|61||
|64|Wildfire|Enemies destroyed by your Fire Bullets explode, hitting other enemies nearby|A|7G|61|1.5|
|65|Frost Bullet|Enemy bullets and tanks near your bullet's path are slowed to {1}% speed|A|5G||75, 1, 1|
|66|Deep Freeze|Your frost slows enemies by a further {1}%|AR|4G|65|10|
|67|Lingering Frost|Your frost lasts {1} additional second|SAR|3G|65|1|
|68|Numbing Cold|Tanks in your frost reload at {1}% speed|A|5G|65|50|
|69|Lightning Bullet|Your bullets each destroy {1} enemy bullet near their path|AD|8G||1, 0.75|
|70|Longer Arcs|Your lightning reaches {1}% further|AR|3G|69|20|
|71|Chain Lightning|When your Lightning Bullet hits an enemy, it also hits the nearest other enemy within {1} tiles|A|7G|69|1.5|
|72|Static Charge|When your lightning destroys a bullet, you reload instantly|SA|5G|69||
|73|Forked Lightning|Your Lightning Bullets each destroy {1} additional bullet|A|5G|69|1|
|74|Portals|Instead of bombs your RMB button now places two linked portals each round. Tanks and bullets that enter one come out of the other|UF|7G||1, 4, 3|
|75|Bulldozer|Once per round, drive into a wall to push it until it hits something, destroying tanks in its way|S|6G||8, 0.25|
|76|Extra Fuel|You can push {1} additional wall each round|SR|3G|75|1|
|77|Bounce Pads|{1} random walls become springy each round. Your bullets bounce off them for free and speed up by {2}%|A|4G||3, 25, 5|
|78|Earthquake|Once per round, destroying an enemy crumbles every wall within {1} tiles of it|AF|5G||2|
|79|Tunnel|Once per round, press Shift to go underground for {1} seconds. You pass under walls and can't be hit or shoot|SF|6G||2|
|80|Extra Shovels|You can tunnel {1} additional time each round|SFR|3G|79|1|
|81|Drift|After you turn sharply, your next bullet within {1} second is {2}% faster|SA|4G||1, 50|
|82|Slipstream|You move {1}% faster for {2} second after an enemy bullet narrowly misses you|SD|4G||30, 1, 0.5|
|83|Afterimage|Using Shift leaves a decoy where you started. Without a Shift ability, Shift just leaves the decoy, once per round|SF|4G|57||
|84|Rewind|Once per round, a hit that would destroy you takes you back to where you were {1} seconds ago|DF|15G||3, 1|
|85|Scout|See enemy upgrades on the map, and re-roll the walls of {1} level after each new level you beat|UF|4G||1|
|86|Wandering Decoy|Your decoys drive around randomly, at {1}% of normal speed|DF|4G|57|50|
|87|Extra Decoys|You can place {1} additional decoy each round|DFR|6G|57|1|
|88|Explosive Decoy|Your decoys explode like one of your bombs when they are destroyed, which only hurts enemies|AF|5G|57||
|89|Tough Decoy|Your decoys take {1} additional hit|DFR|6G|57|1|
|90|Armed Decoy|Your decoys shoot at enemies, with {1} bullet at a time|AF|8G|57|1|
|91|Unstoppable|Your Big Bullets go through every tank they hit instead of stopping at the first|A|5G|21||
|92|Wrecking Ball|Your Big Bullets smash through the first {1} walls they hit, destroying them|A|5G|21|3|
|93|Salvage|Destroying an enemy with a Big Bullet gives you {1} more this round|AF|5G|21|1|
|94|Homing Shells|Your Big Bullets curve towards enemies ahead of them|A|6G|21|60|
|95|Shrapnel|Your Big Bullets burst into {1} normal bullets when they are destroyed|A|6G|21|6|
|96|Elemental Shells|Your Big Bullets also get your Fire, Frost or Lightning Bullet effects|A|4G|21||
|97|Armor Repair|In the Shop, you can restore destroyed Tank Armor for {1}G each|UF|5G|7|3|
|98|Friendly Repair|In the Shop, you can restore destroyed Friendly tanks for {1}G each|UF|5G|38|1|
|99|Insulated Bullets|Enemy lightning can't destroy your bullets|AD|4G|||
|100|More Achievements|Unlocks 3 more achievements|UFR|3G|2||
|101|Hidden Bombs|Enemies don't notice your bombs until {1} seconds before they explode|AF|4G||0.25|
|Categories are defined as:||||||

- B = Basic
- S = Speed
- A = Attack
- D = Defence
- U = Utility
- E = Enemy-only
- F = Player-only
- no E or F = Can be got by either
- R = Repeatable (can be acquired more than once)

Each upgrade also has _modes_ in upgrades.json, written like its category: T = tanks, P = planes, S = ships and R = trains. Every upgrade is in all four modes ("TPSR") except:

- Oil Trail and Bulldozer (T)
- Tunnel and Extra Shovels (TSR), as planes don't go underground
- Drift (TPS), as trains only ever make sharp turns
- Jump, Extra Springs, Heavy Landing, Grapple and Extra Fuel (TP)

An upgrade can also have a "ships" part in upgrades.json, which replaces its name, description or limits in the Ships mode:

- Tunnel is Dive, Extra Shovels is Extra Oxygen and Earthquake is Tidal Wave
- More Bullets, Bullet Hell, Big Bullet, Many Grand Bullets, Salvage and Armed Decoy have double the bullets, one for each gun

It can have a "trains" part in the same way. Tunnel is Underground, and the descriptions of Wrap Around and Extra Shovels are different.

An upgrade never appears in the Shop, or on enemies, in a mode it isn't for. Setting its modes to "" turns it off completely. If its modes are changed, saved runs in a mode it is no longer for lose it when they are loaded and the player gets its starting cost back.

An upgrade can also have a "not_for" in upgrades.json, which lists the enemy types it doesn't suit. It is never picked for the enemies of a level with one of those types (or just for that enemy, when enemies don't share upgrades). Upgrades that require it are ruled out too:

- Heavy: Front Shield (it already has a plate), Dash and Jump (being slow is its weakness) and Smaller Tank
- Sniper: Bank Shots, More Bullets (it fires one shot at a time) and Bombertank (it is never close enough)
- Rusher: Bank Shots (it only shoots when it is close)

An upgrade can also have an "enemy_cost" in upgrades.json, which is what enemies pay for it in place of its cost.

The numbers inside each upgrade are its _limits_, listed in order in upgrades.json (for example `"limits": [1, 4]`). In a description, {1} is replaced by the first limit, {2} by the second, and so on. Limits that aren't in the description still work. This is what each limit controls:

|Upgrade Name|{1}|{2}|{3}|
|:--|---|---|---|
|Re-roll|gold per re-roll|||
|Barter|gold per sale|||
|Faster Shots|% faster|||
|Faster Tank|% faster|||
|Smaller Tank|% smaller|||
|Tank Armor|hits taken|||
|Front Shield|seconds|||
|Full Shield|seconds|||
|Tank Bubble|seconds|||
|Temporary Wall|most tiles per wall|||
|Tank Engineering|extra walls|||
|Bigger Bombs|% bigger bomb|% bigger blast radius||
|More Bombs|extra bombs|||
|Big Bullet|bullets per round|% of normal speed|% of normal size|
|Many Grand Bullets|extra Big Bullets|||
|Bouncy Big Bullets|bounces|||
|Bouncy Bullets|extra bounces|||
|Rubber Bullets|extra bounces|||
|More Bullets|extra bullets|||
|Bullet Hell|extra bullets|||
|Splitting|tanks made|||
|Power Up|% faster|||
|Money Money Money|gold earned|||
|Interesting|gold earned|for each this much gold|most gold each round|
|Cheaper Re-rolls|gold per re-roll|||
|Free Re-rolls|extra re-rolls|gold for each||
|Scraps|gold per scrap|||
|Friendly|friendly tanks|||
|Bombertank|bombs on the field|||
|Quick Reload|% shorter reload|||
|Dash|times normal speed|seconds||
|Longer Dash|extra seconds|||
|Short Fuse|seconds sooner|||
|Momentum|seconds|times normal speed||
|Extra Life|extra lives|||
|Jump|tiles jumped|seconds in the air||
|Extra Springs|extra jumps|||
|Heavy Landing|seconds stunned|tiles it reaches||
|Grapple|pull speed (a tank's normal speed is tank_speed in settings.json)|||
|Wrap Around|seconds of pushing against the edge|||
|Oil Trail|seconds|% of normal speed||
|Reactive Armor|seconds without damage|tiles it reaches||
|Bounty|gold earned|||
|Long Throw|% further|||
|Fire Bullet|instances of armor it goes through|||
|Melting Point|extra instances of armor|||
|Wildfire|tiles it reaches|||
|Frost Bullet|% of normal speed|seconds it lasts|tiles it reaches|
|Deep Freeze|% slower|||
|Lingering Frost|extra seconds|||
|Numbing Cold|% of normal reload speed|||
|Lightning Bullet|bullets destroyed by each bullet|tiles it reaches||
|Longer Arcs|% further|||
|Chain Lightning|tiles it reaches|||
|Forked Lightning|extra bullets destroyed|||
|Portals|pairs of portals|tiles away they can be placed|times each bullet can use them|
|Bulldozer|tiles per second the wall moves|seconds of pushing to start it||
|Extra Fuel|extra pushes|||
|Bounce Pads|springy walls|% faster per bounce|free bounces for each bullet|
|Earthquake|tiles it reaches|||
|Tunnel|seconds underground|||
|Extra Shovels|extra tunnels|||
|Drift|seconds to shoot in|% faster||
|Slipstream|% faster|seconds|tiles that count as a near miss|
|Rewind|seconds it goes back|seconds without damage afterwards||
|Scout|levels to change|||
|Extra Decoys|extra decoys|||
|Tough Decoy|extra hits|||
|Wandering Decoy|percentage of a basic tank's speed|||
|Armed Decoy|bullets on screen at once for each decoy|||
|Wrecking Ball|walls each bullet can destroy|||
|Salvage|Big Bullets gained|||
|Homing Shells|degrees they can turn each second|||
|Shrapnel|bullets|||
|Armor Repair|gold for each|||
|Friendly Repair|gold for each|||
|Hidden Bombs|seconds before it explodes that enemies notice it|||

All upgrades should be defined in a upgrades.json with all 4 attributes (plus an internal name which is just what the current lowercase of Upgrade Name in snake case). If an upgrade isn't in the upgrades.json file, it cannot show up or be acquired

Repeatable upgrades should have the roman numerals for the number of this upgrade that this will be after the first (ie the first faster_shots is "Faster Shots", the second is "Faster Shots II", the tenth is "Faster Shots X"). Each instance of a repeatable upgrade costs 1G more than the last. You cannot buy more than 10 instances of a single repeatable upgrade.

Any upgrades that require another cannot be displayed (or for an enemy - selected) unless at least one instance of each upgrade it requires has been bought.

Specific notes on upgrades:

- 3 - You can only sell upgrades that others you have don't require (and any in the shop become unavailable). Selling repeatable upgrades reduces the cost penalty by 1G
- Upgrades the player started the run with (bought with Mastery, see the GDD) can't be sold, but they count towards the price of the next copy
- 4 - All %'s compound, so -10% twice is -19% from the base
- 7 - When the armour breaks, you lose it forever until you buy another instance of this upgrade or restore it (97), even if you lose the round + you can't sell Armor you have lost
- 7 - Destroyed armor still counts as owned for upgrades that need it, so 8, 9, 10, 56 and 97 stay on offer and keep working. The Shop lists it as lost. It only counts towards the price and limit of new copies again once restored
- 8, 9, 10 - Bombs also destroy shields + when you shoot, the 8 or 9 shield goes down but the 10 shield stays up + enemies should activate their shield when they think a bullet will hit them + shields from 8 and 9 stay up for 3 seconds, the 10 shield for 8 seconds from the start of the round (their limits), and all bullets bounce off them
- 9 - Taking 9 replaces 8's effect
- 10 - Taking 10 does allow you to use 8/9 later, but you can't have both active
- 14 - Temporary walls are limited per round, not by how many are standing
- 14/16 - Every blast destroys the temporary walls it reaches, including enemy bombs, mines, shells and barrels. The wall still protects tanks behind it from that blast
- 14 - The wall is built along the tank's aim, from just in front of the tank to the first wall, tank, bomb or edge of the level, up to its limit of tiles. Each tile of it is destroyed separately
- 14 - Enemies that can't hit any target shoot at temporary walls instead: the tile hiding their target if they can hit it, otherwise the nearest one they can. They ignore City Builder walls, and don't use up a Big Bullet on this
- 16 - As bullets can't destroy these walls, a wall that would leave an enemy the player can't reach stops early to leave a gap
- 14/21/57/74 - While you have an RMB effect, upgrades to the others can be taken but don't affect them unless it references your "alternate shot" generally + the player can pick what the RMB does within the Shop stage
- 21 - The bullet is 150% the size, 80% the speed (its limits) and cannot be destroyed by other bullets.
- 25 - It only makes a tank safe from its own bullets that have bounced off a wall, not its friendly tanks + it doesn't affect Big Bullets
- 28 - Including temp walls
- 29/38 - All enemy tanks must be destroyed + tanks created via effects like these do not give rewards + all bullets hurt all tanks unless a specific upgrade prevents this + each tank created by this moves randomly and shoots at where a random enemy for it currently is
- 30 - A tank with this upgrade will try to shoot its allies until it hits one, the shot does not do damage to the other tank
- 31 - An enemy tank with bank shots will prioritize shots that bounce off walls
- 33 - For every 4G (its second limit) you started the Combat with, not after
- 38 - When the tank is destroyed you lose it forever until you buy another instance of this upgrade or restore it (98) + you can't sell tanks you have lost + the tanks starts as if it's a basic enemy tank and is not controlled by the player + if an enemy gets this it's on their side
- 39 - Each existing and any future tanks get these benefits + once a given friendly tank loses its armor, it loses it forever
- 40 - Any upgrades that affect bombs or "alternate" shots require the enemy to take this one first + the player does not need this
- 1, 2, 3 - Basic upgrades can be sold like any other, including Barter itself (nothing more can be sold until it is bought again). A sold Basic upgrade is offered again in its Row 1 slot, from the next Shop or re-roll
- 47 - You cannot sell this upgrade
- 18 - This was Town Destruction, and has been removed, as every bomb now does what it did. It is paid back as 35 and 45 are
- 35, 45, 49 - These were Even Cheaper Re-Rolls, Shorter Fuse and Hold, and have been removed. 34 and 44 now do the work of the first two, and Hold is a free button in the Shop. A run in progress gets the gold back for the first two, and Mastery gives back its points
- 40 - Enemies drop bombs when their target is close, and use temporary walls when a bullet is heading at them
- 42/50/53/79 - If the player has more than one Shift effect, they can pick what Shift does within the Shop stage
- 50 - A tank in the air can't be hit, but can aim and not shoot + if the landing spot is blocked the jump gets shorter, and if there is nowhere to land it isn't used up + a tank that isn't moving jumps the way it is facing + enemies jump to dodge bullets
- 52/56 - Nearby means within 1.5 tiles (their second limit), and includes the tank's own bullets
- 52 - A stunned tank can't move, aim or shoot. Enemies with this can stun the player and their friendly tanks
- 53 - The edge of the level counts as a wall + the pull stops early if a tank is in the way + the player can shoot while being pulled
- 54 - The player must push against the edge for a moment (its limit), so driving along it is safe + nothing happens if the opposite side is blocked
- 55 - Oil only slows tanks on the other side + several patches at once don't slow more than one
- 57 - Enemies that can see the decoy shoot at it over any other target + the player's own shots and bombs also destroy it + it doesn't count as a friendly tank
- 59 - It doesn't matter what destroys the marked enemy + like other rewards it is only earned the first time a level is beaten, so no enemy is marked in replays
- 60 - The distance is measured from the edge of the tank, and bombs still stop at walls
- 61/65/69 - A tank only uses one of these at a time. The player can own more than one and picks which is equipped within the Shop stage. Upgrades for the others can be taken but do nothing until theirs is equipped + an enemy can't be given more than one of the three
- 61/65/69 - These affect a tank's normal bullets, not Big Bullets unless it has Elemental Shells
- 61 - The bullet carries on into the tank, so it destroys a tank that has only one armor left + each bullet can go through one instance of armor, plus one per Melting Point + Reactive Armor still destroys the bullet
- 63 - Both the shield and the bullet are destroyed
- 64 - Nearby means within 1.5 tiles (its limit) without a wall in the way + it hurts everyone on the other side to the shooter, except tanks behind a shield + it does not set off further explosions
- 65 - Frost covers everything within about 1 tile of the path, even past walls, and lasts for 1 second (its third and second limits) + it only slows the other side's tanks and bullets + several bullets' frost doesn't add up + jumping tanks aren't slowed
- 66 - All %'s compound, so the first one is 75% x 90% = 67.5% speed
- 69 - Each bullet destroys only its limit of enemy bullets, nearest first + lightning reaches 0.75 tiles from the bullet (its second limit), even past walls + it doesn't destroy Big Bullets + two enemy Lightning Bullets destroy each other + bullets destroyed this way don't count towards Deflector
- 71 - There can't be a wall or shield in the way of the second enemy, and it doesn't chain any further
- 74 - A portal goes on the tile the player points at, or as near to it as walls and its range (its second limit) allow + nothing happens until both are placed + any tank or bullet can use them, on either side, but bombs can't + bullets keep their direction and can go through 3 times (its third limit) + a tank must move off a portal before using it again, and can't go through if a tank is in the way at the other end + enemies don't aim through them
- 74 - Pushed walls and temporary walls stop at portals
- 75 - The tank must drive straight at the wall for a moment (its second limit) + the wall stops at another wall, a bomb, a portal or the edge + it damages any tank on either side except the one pushing, and stops if that tank survives + temporary walls can be pushed too + it isn't used up if the wall can't move
- 75 - A wall that would cut off part of the level where it stops crumbles instead
- 75 - Enemies push a wall when a target is straight behind it
- 77 - The same walls are springy in the preview and every time the level is played + only bullets from the side with the upgrade bounce for free, up to 5 times each (its third limit) + they have no effect on Ghost Bullets
- 78 - It is saved until an enemy with a wall near it is destroyed + it includes temporary and City Builder walls
- 79 - Enemies can't see a tank that is underground + pressing Shift again comes up early, where there is room + if time runs out under a wall or tank, it comes up at the nearest free tile
- 81 - A sharp turn is about 90 degrees, and two quick half turns count
- 82 - A near miss is within half a tile (its third limit) + bullets that a shield bounces don't count
- 83 - These decoys are extra, so they don't use up the ones from Decoy
- 83/86/87/88/89/90 - These apply to every decoy, including ones left by Afterimage
- 84 - It happens after armor and shields are used up + nothing can hurt the tank for 1 second afterwards (its second limit) + the life is not lost + if something is in the way there, it goes to the next place along its path with room
- 85 - Used from the preview of a level that hasn't been beaten + the enemies and their upgrades stay the same, but they start in new places + replays don't give another use
- 88 - Upgrades to bombs apply + the blast never hurts the player, friendly tanks or other decoys, but any barrels it sets off can
- 86 - The player's own speed upgrades don't change a decoy's speed
- 90 - Decoys shoot normal bullets as often as a basic enemy does, but each has to wait for its last bullet to be gone
- 91 - Each bullet hurts a tank once, so a tank with armor survives it + shields still bounce it, and walls still stop it
- 92 - It includes temporary and City Builder walls, but not the edges of the level + with Bouncy Big Bullets, it smashes walls first and then bounces
- 93 - Each Big Bullet can only win back one use, however many enemies it destroys + decoys don't count, and neither do enemies destroyed by its other effects (such as Shrapnel)
- 94 - They only turn towards targets they can see within 90 degrees of the way they are going + the turn is slow enough to dodge
- 95 - The bullets fly out evenly in every direction, with the tank's other bullet upgrades, and can hurt the tank that shot them + they don't count towards how many bullets a tank can have + they don't hurt the tank the Big Bullet burst on
- 97/98 - The price never goes up + everything destroyed earlier in the run can be restored, including before this was bought + sold upgrades can't be restored + there can still be no more than 10 of each + restoring one makes the next new copy cost 1G more, as owning it normally does
- 98 - A restored tank comes back like a new one, so it has armor with Better Friendlies. A tank that has only lost its armor can't be repaired
- 99 - Lightning ignores these bullets, so it isn't used up on them and Static Charge gets nothing + it only covers the tank's own bullets, not those of its friendly tanks or decoys + it doesn't protect tanks from Chain Lightning
- 100 - It can be bought until every achievement is unlocked (3 times, with 12 achievements) + only unlocked achievements are recorded, so one completed before it was unlocked can still be earned by replaying the level
- 101 - Your own friendly tanks still notice your bombs + it doesn't affect barrels
- All bombs, mines, shells and barrels destroy bullets in their blast, whoever fired them, except Big Bullets and any behind a wall
