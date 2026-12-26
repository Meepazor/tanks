# Tank Roguelike --- Upgrades and Achievements

> **Status:** Initial draft  
> **Purpose:** Working document for defining the game's structure, mechanics and content. Details that have not yet been decided are marked **TBD**.

## 1. Achievements

Each round a player may earn achievements by playing in a certain way, each achievement giving 1 additional gold and every 2 achievements done at once giving 1 additional gold.

Below is a table of the possible achievements, all of which can be earned once a player has unlocked achievements:

|Achievement Name|Achievement Description|Internal Desc (what it actually requires)|
|:--|---|---|
|Sniper|Every shot hit an enemy|Clicks LMB at least once|
|Main Fire Only|Only used your main fire|Did not click RMB, clicks LMB at least once|
|Alternate Fire Only|Only used your alternate fire|Did not click LMB, clicks RMB at least once|
|Passive|Did not shoot a single time|Did not click LMB or RMB|
|Broken Down|Did not move|Did not click WASD|
|Speedrun|Completed a round in under 10 seconds||
|Bank Shot Artist|Hit an enemy with a bullet that bounced off a wall||
|Deflector|Shot three or more enemy bullets||
|Friendly Enemy Fire|An enemy shot itself or another enemy||
|Demolition Expert|Destroy every wall||
|Very Close Quarters|Hit an enemy from close|Within the same radius as a bomb, when the damage hits the enemy rather than when you fire it|
|Long Range|Hit an enemy from very far away|Hit an enemy from X% away (defined in settings.json and as a % of the map size)|
|A player can see the achievements they've unlocked for the level.|||
|They can also see any achievements they haven't unlocked for the level but have unlocked in another level.|||

## 2. Upgrades

Below is a table of the possible upgrades:

|ID|Upgrade Name|Upgrade Description|Category|Cost|Requires|
|:--|:--|---|---|---|---|
|1|Re-roll|You can re-roll the Shop for 3G|BF|3G||
|2|Achievements|You can get Achievements|BF|3G||
|3|Barter|You can sell upgrades for 2G|BF|3G||
|4|Faster Shots|Increase your bullet speed by 10%|SR|3G||
|5|Faster Tank|Increase your tank speed by 10%|SR|3G||
|6|Smaller Tank|Decrease your tank size by 4%|DR|3G||
|7|Tank Armor|Take 1 additional hit before losing (does not refresh)|DR|5G||
|8|Front Shield|Press Space to raise a shield in front of where you're aiming for 3 seconds, once per round. Bullets bounce off the shield|D|5G|7|
|9|Full Shield|Press Space to raise a shield around your tank for 3 seconds, once per round. Bullets bounce off the shield|D|8G|8|
|10|Tank Bubble|You start each round with an additional shield that lasts 5 seconds. Bullets bounce off the shield|D|8G|8|
|11|Friendly Fire Defence|Your bullets no longer destroy your tank, but can destroy your armor/shields.|D|6G||
|12|Friendly Fire Immunity|Your bullets no longer destroy your tank, armor or shields|D|6G|11|
|13|Friendly Bomb Immunity|Your bombs no longer destroy your tank, armor or shields|D|6G|12|
|14|Temporary Wall|Instead of bombs your RMB button builds a wall up to 6 tiles long, once per round. Bullets destroy parts they hit|D|8G||
|15|Tank Engineering|You can shoot an additional temporary wall each round that dies when a bullet hits it|DR|3G|14|
|16|City Builder|Your temporary wall can only be destroyed by bombs|D|6G|14|
|17|Bigger Bombs|Your bombs are 10% bigger and have a 10% bigger radius|AR|4G||
|18|Town Destruction|Your bombs can destroy temporary walls|A|4G|17|
|19|City Destruction|Your bombs can destroy any wall|A|8G|18|
|20|More Bombs|You can deploy an additional bomb|AR|4G||
|21|Big Bullet|Instead of bombs your RMB button now shoot one slower, larger bullet per round|A|6G||
|22|Many Grand Bullets|You can shoot an additional Big Bullet each round|AR|4G|21|
|23|Bouncy Big Bullets|Your Big Bullets bounce off walls once|A|7G|21|
|24|Bouncy Bullets|Your bullets bounce off walls an additional time|AR|3G||
|25|Rubber Bullets|Your bullets bounce off walls an additional three times, but require two hits to destroy a tank|AS|6G|24|
|26|More Bullets|You can have an additional bullet|AR|3G||
|27|Bullet Hell|You can have 4 additional bullets|A|10G|26|
|28|Ghost Bullets|Your bullets only bounce off the edges and go through other walls|A|8G|24|
|29|Splitting|When you die, split into two basic tanks|UDE|8G||
|30|Power Up|When you shoot an ally for the first time each round, give that ally +20% movement and bullet speed|USE|8G||
|31|Bank Shots|You can calculate using shots that hit walls|UAE|5G|24|
|32|Money Money Money|At the end of each round, earn 1G|UFR|5G||
|33|Interesting|At the end of each round, earn 1G per 5G you started with|UF|5G||
|34|Cheaper Re-rolls|Your re-rolls cost 2G|UF|2G|1|
|35|Even Cheaper Re-Rolls|Your re-rolls cost 1G|UF|4G|34|
|36|Free Re-rolls|You get an additional 0G re-roll|UFR|4G|34|
|37|Scraps|Enemy tanks leave scraps when destroyed - run over them to get 0.5G|UF|6G||
|38|Friendly|You get an additional basic friendly tank|UR|5G||
|39|Better Friendlies|Your friendly tanks start with Faster Shots, Faster Tank and Tank Armor|U|5G|38|
|40|Bombertank|You now have one bomb on the field at any one time|UE|2G||
|41|Quick Reload|Decrease your reload time by 10%|SAR|2G||
|42|Dash|Press shift once per round to move 2x as fast for 3 seconds|S|4G||
|43|Longer Dash|Your dash lasts an extra second|SR|3G|42|
|44|Short Fuse|Your bombs explode 1 second sooner|SA|4G||
|45|Shorter Fuse|Your bombs explode 1 second sooner|SA|3G|44|
|46|Momentum|For the first 2 seconds after a kill you move 1.5x as fast|S|5G||
|47|Extra Life|Get an additional life|DFR|8G||
|48|Laser Sight|Shows your shots' paths, including bounces|UF|8G||
|49|Hold|Keep the rest of this Shop for the next one (single use)|UFR|0G||
|50|Jump|Press Shift once per round to leap 2 tiles the way you're moving, over walls, bombs and bullets|S|5G||
|51|Extra Springs|You can jump an additional time each round|SR|3G|50|
|52|Heavy Landing|Landing a jump destroys nearby bullets and stuns nearby enemies for 1 second|SA|5G|50|
|53|Grapple|Press Shift once per round to pull yourself quickly to the wall you're aiming at|SF|4G||
|54|Wrap Around|Drive off one edge of the level to appear at the opposite edge|SF|6G||
|55|Oil Trail|You leave a trail of oil that lasts 3 seconds. Enemies driving over it move at half speed|SU|5G||
|56|Reactive Armor|When your armor takes a hit, nearby bullets are destroyed and you can't be hurt for 1 second|D|5G|7|
|57|Decoy|Instead of bombs your RMB button now places a fake tank that enemies shoot at until it's hit, once per round|DF|5G||
|58|Remote Detonator|When you have no bombs left to place, RMB explodes your oldest one|AF|4G||
|59|Bounty|One enemy is marked in gold each round. If it's the first one destroyed, earn 2G|UF|4G||
|60|Long Throw|Your bombs are placed 10% further away from you|AR|3G||
|61|Fire Bullet|The first instance of armor your bullet hits does not destroy the bullet|A|5G||
|62|Melting Point|Your Fire Bullets go through an additional instance of armor|AR|4G|61|
|63|Burn Through|Your Fire Bullets destroy shields instead of bouncing off them|A|5G|61|
|64|Wildfire|Enemies destroyed by your Fire Bullets explode, hitting other enemies nearby|A|7G|61|
|65|Frost Bullet|Enemy bullets and tanks near your bullet's path are slowed to 75% speed|A|5G||
|66|Deep Freeze|Your frost slows enemies by a further 10%|AR|4G|65|
|67|Lingering Frost|Your frost lasts an additional second|SAR|3G|65|
|68|Numbing Cold|Tanks in your frost reload at half speed|A|5G|65|
|69|Lightning Bullet|Enemy bullets near your bullet's path are destroyed|A|6G||
|70|Longer Arcs|Your lightning reaches 20% further|AR|3G|69|
|71|Chain Lightning|When your Lightning Bullet hits an enemy, it also hits the nearest other enemy within 3 tiles|A|7G|69|
|72|Static Charge|When your lightning destroys a bullet, you reload instantly|SA|5G|69|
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

All upgrades should be defined in a upgrades.json with all 4 attributes (plus an internal name which is just what the current lowercase of Upgrade Name in snake case). If an upgrade isn't in the upgrades.json file, it cannot show up or be acquired

Repeatable upgrades should have the roman numerals for the number of this upgrade that this will be after the first (ie the first faster_shots is "Faster Shots", the second is "Faster Shots II", the tenth is "Faster Shots X"). Each instance of a repeatable upgrade costs 1G more than the last. You cannot buy more than 10 instances of a single repeatable upgrade.

Any upgrades that require another cannot be displayed (or for an enemy - selected) unless at least one instance of each upgrade it requires has been bought.

Specific notes on upgrades:

- 3 - You can only sell upgrades that others you have don't require (and any in the shop become unavailable). Selling repeatable upgrades reduces the cost penalty by 1G
- 4 - All %'s compound, so -10% twice is -19% from the base
- 7 - When the armour breaks, you lose it forever until you buy another instance of this upgrade, even if you lose the round + you can't sell Armor you have lost
- 8, 9, 10 - Bombs also destroy shields + when you shoot your shield goes down + enemies should activate their shield when they think a bullet will hit them + shields from 8 and 9 stay up for 3 seconds, the 10 shield for 5 seconds from the start of the round (both defined in settings.json), and all bullets bounce off them
- 9 - Taking 9 replaces 8's effect
- 10 - Taking 10 does allow you to use 8/9 later, but you can't have both active
- 14 - Temporary walls are limited per round, not by how many are standing
- 14 - The wall is built along the tank's aim, from just in front of the tank to the first wall, tank, bomb or edge of the level, up to 6 tiles (defined in settings.json). Each tile of it is destroyed separately
- 14 - Enemies that can't hit any target shoot at temporary walls instead: the tile hiding their target if they can hit it, otherwise the nearest one they can. They ignore City Builder walls, and don't use up a Big Bullet on this
- 16 - As bullets can't destroy these walls, a wall that would leave an enemy the player can't reach stops early to leave a gap
- 14/21/57 - While you have an RMB effect, upgrades to the others can be taken but don't affect them unless it references your "alternate shot" generally + the player can pick what the RMB does within the Shop stage
- 21 - The bullet is 150% the size, 50% the speed and cannot be destroyed by other bullets.
- 25 - Armor, other bullets, bombs, temp walls and shields can only take one rubber bullet before being destroyed
- 28 - Including temp walls
- 29/38 - All enemy tanks must be destroyed + tanks created via effects like these do not give rewards + all bullets hurt all tanks unless a specific upgrade prevents this + each tank created by this moves randomly and shoots at where a random enemy for it currently is
- 30 - A tank with this upgrade will try to shoot its allies until it hits one, the shot does not do damage to the other tank
- 31 - An enemy tank with bank shots will prioritize shots that bounce off walls
- 33 - For every 5G you started the Combat with, not after
- 38 - When the tank is destroyed you lose it forever until you buy another instance of this upgrade + you can't sell tanks you have lost + the tanks starts as if it's a basic enemy tank and is not controlled by the player + if an enemy gets this it's on their side
- 39 - Each existing and any future tanks get these benefits + once a given friendly tank loses its armor, it loses it forever
- 40 - Any upgrades that affect bombs or "alternate" shots require the enemy to take this one first + the player does not need this
- 1, 2, 3 - Basic upgrades can be sold like any other, including Barter itself (nothing more can be sold until it is bought again). A sold Basic upgrade is offered again in its Row 1 slot, from the next Shop or re-roll
- 47 - You cannot sell this upgrade
- 49 - You cannot sell this upgrade. It is used up after one Shop, each new purchase costs 1G more, and it does not count towards category odds
- 40 - Enemies drop bombs when their target is close, and use temporary walls when a bullet is heading at them
- 42/50/53 - If the player has more than one Shift effect, they can pick what Shift does within the Shop stage
- 50 - A tank in the air can't be hit, but can aim and not shoot + if the landing spot is blocked the jump gets shorter, and if there is nowhere to land it isn't used up + a tank that isn't moving jumps the way it is facing + enemies jump to dodge bullets
- 52/56 - Nearby means within 1.5 tiles (defined in settings.json), and includes the tank's own bullets
- 52 - A stunned tank can't move, aim or shoot. Enemies with this can stun the player and their friendly tanks
- 53 - The edge of the level counts as a wall + the pull stops early if a tank is in the way + the player can shoot while being pulled
- 54 - The player must push against the edge for a moment (defined in settings.json), so driving along it is safe + nothing happens if the opposite side is blocked
- 55 - Oil only slows tanks on the other side + several patches at once don't slow more than one
- 57 - Enemies that can see the decoy shoot at it over any other target + the player's own shots and bombs also destroy it + it doesn't count as a friendly tank
- 59 - It doesn't matter what destroys the marked enemy + like other rewards it is only earned the first time a level is beaten, so no enemy is marked in replays
- 60 - The distance is measured from the edge of the tank, and bombs still stop at walls
- 61/65/69 - A tank can only have one of these three at a time. While it has one, the other two can't be displayed, bought or picked for an enemy. The player can sell theirs (once nothing that requires it is left) to get a different one
- 61/65/69 - These affect a tank's normal bullets, not Big Bullets
- 61 - The bullet carries on into the tank, so it destroys a tank that has only one armor left + each bullet can go through one instance of armor, plus one per Melting Point + Reactive Armor still destroys the bullet
- 63 - Both the shield and the bullet are destroyed
- 64 - Nearby means within 1.5 tiles (defined in settings.json) without a wall in the way + it hurts everyone on the other side to the shooter, except tanks behind a shield + it does not set off further explosions
- 65 - Frost covers everything within about 1 tile of the path, even past walls, and lasts for 1 second (both defined in settings.json) + it only slows the other side's tanks and bullets + several bullets' frost doesn't add up + jumping tanks aren't slowed
- 66 - All %'s compound, so the first one is 75% x 90% = 67.5% speed
- 69 - Lightning reaches 0.75 tiles from the bullet (defined in settings.json), even past walls + it doesn't destroy Big Bullets + two enemy Lightning Bullets destroy each other + bullets destroyed this way don't count towards Deflector
- 71 - There can't be a wall or shield in the way of the second enemy, and it doesn't chain any further