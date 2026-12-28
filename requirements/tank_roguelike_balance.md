# Tank Roguelike: Upgrade Balance Check

Which upgrades look too strong or too weak for their price, from simulated fights. The numbers below are from before the changes listed at the end.

**Checked:** 27 December 2026, tanks only, Positions 2 to 9

## How it was tested

A computer player fought with the same controls as a person. It dodges, leads its shots, and uses bombs, shields and Shift abilities. It won 77% of its fights.

1. **Main run:** 18,680 fights with random upgrades, with a realistic amount of gold spent for each Position. This gave an estimate for each upgrade
2. **Direct test:** about 590 pairs of fights for each of the 16 upgrades that stood out. Both fights in a pair were the same except for that one upgrade. Half used a sharper player and half a clumsier one

"Points" are percentage points of the chance to win a fight, so +10 could be 70% becoming 80%. The ± is the likely margin of error.

**What it can't tell:** it isn't a person. It doesn't plan ahead, set traps or aim clever ricochets, so upgrades that reward planning may be better than they look here. It can't judge how fun something is.

## Looks too strong

| Upgrade | Cost | Direct test | Why it stands out |
|---|---|---|---|
| Achievements | 3G | Worked out from the rules | Pays for each level separately, and replays count. Getting all 12 on one level pays 12G or more, when a normal win pays 3 to 6G. Even without trying, the computer player earned about 1.7G a win |
| Rewind | 10G | +17 ±3 | The biggest effect of any upgrade, in every fight, and it is never used up |
| Armor Repair | 5G | Worked out from the rules | One Tank Armor adds +13 ±3 and lasts about 3 fights. Getting it back costs 2G, when a new one costs 4G or more |
| Lightning Bullet | 6G | +11 ±4 | More than twice the next best element in the main run, even after being cut to one bullet |
| Interesting | 5G | Worked out from the rules | No limit on what it pays. With 20G saved it gives 5G a win |

Tank Armor on its own looks fair. For each life it saves, it costs about the same as Extra Life.

## Looks too weak

| Upgrade | Cost | Direct test | Why it stands out |
|---|---|---|---|
| Rubber Bullets | 6G | −22 ±5 | Halving your damage costs far more than 3 bounces give back |
| Explosive Decoy | 5G | −11 ±4 | A decoy is placed about 1 tile away but its blast reaches 1.5 tiles, so it often destroys you |
| Bouncy Bullets | 3G | −7 ±4 | Bullets stay out longer, so you shoot 12% less often, and your own ricochets hit you. A person who aims ricochets will do better. Ghost Bullets needs it first |
| Tank Bubble | 8G | −1 ±1 | Shooting drops it, and enemies don't shoot for the first 1.5 seconds, so little of it is used. It also needs 9G of other upgrades first |
| Friendly Fire Immunity | 6G | 0 ±1 | It only matters when your own bullet hits your armor, which is rare |
| Friendly | 4G | Main run only: +1 ±3 | 83% of friendly tanks are lost in the fight they are taken into |

## Tested and looks fine

- **Drift** (+5 ±4), **Tunnel** (+4 ±2) and **Faster Shots** (+2 ±4) give fair value
- **Temporary Wall** (+3 ±3) and **Big Bullet** (0 ±4) are no better than the bombs they replace, for 8G and 6G. A player who plans will get more from both
- **Bigger Bombs** (−2 ±3) needs care, as the blast can outgrow how far away bombs are placed
- **Decoys:** one plain Decoy did nothing measurable. A full set (Wandering, Armed, 2 Tough and 2 Extra) took wins from 68% to 77% in 380 fights, for 43G. That is fair, so the raised prices work

## On enemies

How much the player's chance of winning drops when every enemy has one copy, from the main run:

| Upgrade | Points | |
|---|---|---|
| Reactive Armor | −18 ±7 | The strongest for its price (5G, needs Tank Armor) |
| Temporary Wall | −16 ±9 | Needs Bombertank, so it is rare |
| Front Shield | −15 ±7 | |
| Splitting | −13 ±5 | Costs 10G, so this is fair |
| Friendly | −8 ±3 | Much better for enemies than for the player |

Bank Shots, Power Up and Ghost Bullets seem to waste an enemy's gold: the player did 9 to 10 points **better** against them.

## Every upgrade in the main run

Best value for its price first. Use this for the rough order, not the exact numbers: they are estimates from mixed builds, and the direct tests above are more reliable where the two differ. Drift, Tank Bubble and the Big Bullet upgrades are too low here, as the computer player used them badly until the direct tests.

| Upgrade                | Cost | Points for each copy | Margin |
| ---------------------- | ---- | -------------------- | ------ |
| Tank Armor             | 4G   | +18                  | ±3     |
| Rewind                 | 10G  | +17                  | ±4     |
| Faster Shots           | 3G   | +4                   | ±2     |
| Lightning Bullet       | 6G   | +6                   | ±4     |
| More Bullets           | 3G   | +3                   | ±2     |
| Extra Springs          | 3G   | +3                   | ±3     |
| Tunnel                 | 6G   | +6                   | ±4     |
| Heavy Landing          | 5G   | +4                   | ±4     |
| Jump                   | 5G   | +4                   | ±3     |
| Front Shield           | 5G   | +4                   | ±4     |
| Faster Tank            | 3G   | +2                   | ±2     |
| Numbing Cold           | 5G   | +4                   | ±4     |
| Extra Shovels          | 3G   | +2                   | ±4     |
| Dash                   | 4G   | +3                   | ±3     |
| Chain Lightning        | 7G   | +4                   | ±4     |
| Lingering Frost        | 3G   | +2                   | ±3     |
| Wrecking Ball          | 5G   | +3                   | ±4     |
| Afterimage             | 4G   | +2                   | ±4     |
| Melting Point          | 4G   | +2                   | ±3     |
| Many Grand Bullets     | 4G   | +2                   | ±3     |
| Smaller Tank           | 3G   | +1                   | ±2     |
| Momentum               | 5G   | +2                   | ±3     |
| Frost Bullet           | 5G   | +2                   | ±3     |
| Fire Bullet            | 5G   | +2                   | ±3     |
| Extra Fuel             | 3G   | +1                   | ±3     |
| City Destruction       | 8G   | +3                   | ±5     |
| Deep Freeze            | 4G   | +2                   | ±3     |
| Wandering Decoy        | 4G   | +2                   | ±4     |
| Static Charge          | 5G   | +2                   | ±4     |
| Quick Reload           | 2G   | +1                   | ±2     |
| Wildfire               | 7G   | +2                   | ±4     |
| Full Shield            | 8G   | +3                   | ±5     |
| Forked Lightning       | 5G   | +2                   | ±4     |
| Ghost Bullets          | 8G   | +2                   | ±4     |
| Friendly Fire Defence  | 6G   | +2                   | ±3     |
| Bullet Hell            | 10G  | +2                   | ±5     |
| Insulated Bullets      | 4G   | +1                   | ±3     |
| Friendly               | 4G   | +1                   | ±2     |
| Remote Detonator       | 4G   | +1                   | ±3     |
| Town Destruction       | 4G   | 0                    | ±4     |
| Longer Arcs            | 3G   | 0                    | ±3     |
| Reactive Armor         | 5G   | 0                    | ±4     |
| Unstoppable            | 5G   | 0                    | ±4     |
| Earthquake             | 5G   | 0                    | ±3     |
| Slipstream             | 4G   | 0                    | ±2     |
| Bouncy Big Bullets     | 7G   | 0                    | ±4     |
| Tough Decoy            | 6G   | 0                    | ±4     |
| Burn Through           | 5G   | 0                    | ±4     |
| Long Throw             | 3G   | 0                    | ±3     |
| Grapple                | 4G   | 0                    | ±3     |
| Friendly Bomb Immunity | 6G   | -1                   | ±5     |
| Shorter Fuse           | 3G   | 0                    | ±4     |
| Better Friendlies      | 5G   | -1                   | ±4     |
| Homing Shells          | 6G   | -1                   | ±4     |
| Bulldozer              | 6G   | -1                   | ±3     |
| Tank Engineering       | 3G   | -1                   | ±4     |
| Shrapnel               | 6G   | -2                   | ±4     |
| Bounce Pads            | 4G   | -1                   | ±2     |
| Short Fuse             | 4G   | -1                   | ±4     |
| Oil Trail              | 5G   | -2                   | ±3     |
| Salvage                | 5G   | -2                   | ±4     |
| City Builder           | 6G   | -2                   | ±5     |
| Decoy                  | 5G   | -2                   | ±4     |
| Big Bullet             | 6G   | -3                   | ±4     |
| Temporary Wall         | 8G   | -4                   | ±5     |
| Tank Bubble            | 8G   | -4                   | ±5     |
| More Bombs             | 4G   | -2                   | ±3     |
| Elemental Shells       | 4G   | -2                   | ±4     |
| Extra Decoys           | 6G   | -4                   | ±4     |
| Friendly Fire Immunity | 6G   | -4                   | ±4     |
| Armed Decoy            | 8G   | -6                   | ±4     |
| Longer Dash            | 3G   | -2                   | ±3     |
| Drift                  | 4G   | -4                   | ±2     |
| Bigger Bombs           | 4G   | -5                   | ±3     |
| Bouncy Bullets         | 3G   | -6                   | ±2     |
| Explosive Decoy        | 5G   | -16                  | ±4     |
| Rubber Bullets         | 6G   | -27                  | ±3     |

## Not tested

- **Gold and Shop upgrades:** Money Money Money pays for itself after 5 wins. Scraps pays 1 to 2.5G a win, so it overtakes it from Position 3
- **Portals, Wrap Around, Laser Sight and Scout:** these depend on planning, which the computer player doesn't do
- **Planes and Ships:** upgrades may be worth more or less there

## Changes made because of this

Made on 27 December 2026, after the tests above:

| Upgrade | Before | Now |
|---|---|---|
| Achievements | 3G, unlocks all 12 | 3G, unlocks 3 at random. The new More Achievements (3G, repeatable) unlocks 3 more |
| Rewind | 10G | 15G |
| Armor Repair | 2G each | 3G each |
| Lightning Bullet | 6G | 8G |
| Interesting | No limit | At most 3G a level |
| Rubber Bullets | 3 extra bounces, half damage | 2 extra bounces, full damage. Once they bounce, bullets can't hurt you or use up your bullet limit |
| Explosive Decoy | Hurts you too | Only hurts enemies |
| Bouncy Bullets | 3G | 2G |
| Tank Bubble | 5 seconds, dropped by shooting | 8 seconds, stays up when you shoot |
| Friendly Fire Immunity | 6G | 3G |
| Friendly Repair | 2G each | 1G each |
| Friendly | 4G | 2G for the player, 4G for enemies |
| Ghost Bullets | Enemies could have it | Player only |

The upgrades whose effects changed were tested again with new pairs of fights:

| Upgrade | Before | Now | Pairs |
|---|---|---|---|
| Rubber Bullets | −22 ±5 | +11 ±4 | 444 |
| Tank Bubble | −1 ±1 | +2 ±2 | 443 |
| Explosive Decoy | −11 ±4 | 0 ±1 | 910 |

- **Rubber Bullets** lets you shoot about 37% more often, and your ricochets no longer hit you. It needs Bouncy Bullets, which cost about 7 points on its own, so the two together are worth roughly +5 for 8G
- **Tank Bubble** is hard to measure on the player. It needs Tank Armor and Front Shield first, and with those the computer player already won 89% of its fights
- **Explosive Decoy** no longer hurts you, but it only changed the result of about 1 fight in 28
- **On enemies:** one enemy with Tank Bubble lowers the player's chance of winning by 9 ±7 points, as it can now shoot from inside. Rubber Bullets makes no clear difference (−1 ±5)

The other changes are to prices, gold or who can have an upgrade, so they weren't tested again.

Made on 28 December 2026, from the human testing notes below:

| What | Before | Now |
|---|---|---|
| Hidden Bombs | | New (4G, player only): enemies don't notice your bombs until 0.25 seconds before they explode |
| Short Fuse | 1 second sooner | 2 seconds sooner. Shorter Fuse is removed |
| Blasts | Passed through bullets | Destroy them, whoever set off the blast |
| Town Destruction | 4G, let your bombs destroy temporary walls | Removed. Every bomb, mine, shell and barrel destroys them, including enemy ones |
| City Destruction | Needed Town Destruction | Needs Bigger Bombs |
| Tank Armor | Shields and Reactive Armor weren't offered once it was destroyed | Destroyed armor still counts for them |
| Re-roll | 3G each | 2G each |
| Cheaper Re-rolls | 2G, re-rolls cost 2G | 3G, re-rolls cost 1G. Even Cheaper Re-Rolls is removed |
| Free Re-rolls | 4G | 3G |
| Hold | An upgrade | A free button in the Shop, which can't be used twice in a row |
| Achievements | Random, 1G each and extra for several at once | Fixed groups, paying 1G to 3G by difficulty |
| Speedrun | 10 seconds | 10 seconds, plus 2 for each Position |
| Demolition Expert | Destroy every wall | Destroy an enemy with a bomb or barrel |
| Heavy | 65% speed, from Position 3 | 55% speed, from Position 5 |
| Ram | Charges every 4 seconds, stunned for 1.5 | Charges every 3 seconds, stunned for 1.2 |

**Hidden Bombs** was planned with a 1 second warning, but that changed almost nothing. With 227 bombs placed next to enemies, they destroyed one 18 times without the upgrade, 20 times with a 1 second warning, 27 with 0.5 and 45 with 0.25.

# Human Testing

## Tanks

Most testing has been done with tanks, so this will cover a lot.

Most upgrades feel good, with lightning still being a standout but fire and frost have their own small benefits. It may make sense in future to give the other two more interactions with the map (freezing ice, melting water, larger explosions, etc), but for now it feels fine that one is better than the others. 

Re-rolling seems weak and I often end up selling it later to buy something, but granted that I haven't got past position 9 it's likely a consequence of being early game.

Having upgrades at the start seems very strong (due to mastery), especially when coupled with lots of smaller and repairable friendlies, but the loss of life causing you to retry the level without them goes a long way to balancing it

For the bosses:
-  Mother - Trickiest, causes the games to quickly become a bullet hell and even the baby tanks that spawn out of it can cause issues
-  Ram - Easiest, the pathing for the ram often doesn't do much and the stun after it reliably leaves it vulnerable for 1-2 shots
-  Mortar - The changes since its first version have made it more manageable on all modes, but it does still prove a good challenge, especially on Ice and crowded levels
-  Minelayer - I've never died to one of its mines, but it definitely has. Not quite as easy as the ram as its effect isn't as much as an overt downside than the ram.

For the types:
-  Support - Can be tricky to deal with in levels with a lot of walls, but always feels fair
-  Sniper - Not overtly strong, unless you don't focus on it for too long when it will just kill you, perfect balancing
-  Heavy - By far the strongest, often cornering the player and making it very tricky to play against. Often more difficult than the Ram or Minelayer and could even swap with one of them
-  Rusher - Hard, especially when it has any armor. Really incentivizes having Fire bullets ready or it will just kill you

For the levels:
-  Empty levels are trickier than the others, with less cover that the enemy AI can't deal with as well as a human
-  Very busy levels can be tricky with some of the above and especially when the player allows themselves to get cornered

The other person I got to play this did mention it was repetitive even while having the first three unlocked at the start, but as a roguelike that is very much intentional and I wouldn't agree with this.

### Other Modes

#### Planes

Feedback from another person is that it is the most fun to play, although I do prefer tanks and ships to it at the moment. It can be very quick and sometimes the deaths seem unavoidable, but this is intentional

#### Ships

Takes some specific getting used to and levels are always much slower with Ships. The money spending to fix the hull (even if max 1 per level) does really make you feel limited in what you can buy

#### Trains

The limited testing from this makes it really feel much trickier than the others, and while there are no difficulty levels, I think this is fine and not something that should be implemented as the various modes provide this. It may be that I can get the movement working for trains, but for now I can't get passed 2-3 levels.

### Upgrades

| Upgrade                 | Power | Notes                                                                                                                                                                                                                                                                                                                                             |
| ----------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Re-roll                 | 1     | Without going very far or setting up a lot of money making, this never seems worth it beyond getting the extra shop slot                                                                                                                                                                                                                          |
| Achievements            | 3     | Definitely weaker than before, and no longer an autopick. The variety of what Achievements it unlocks can feel like it's a big RNG early so may benefit from being specific upgrades at each level to reduce this - also some achievements don't make sense with how the game has gone and may need to be reworked in future                      |
| Barter                  | 3     | Useful, never feels overtly strong but one you will always want to end up getting (which is intentional for basics)                                                                                                                                                                                                                               |
| Faster Shots            | 3.5   | Very useful, especially with further and further upgrades                                                                                                                                                                                                                                                                                         |
| Faster Tank             | 3     | Doesn't feel as impactful as faster shots, despite being the same % increase, as the AI does account for this (could they be set to not?)                                                                                                                                                                                                         |
| Smaller Tank            | 2     | The % is likely too small, as this never seems to feel as much of an upgrade                                                                                                                                                                                                                                                                      |
| Tank Armor              | 3     | Very strong in the enemy's hands, not so much with the player until they get the repair upgrade                                                                                                                                                                                                                                                   |
| Front Shield            | 2.5   | As the upgrade to Tank Armor disappears when you lose it, it's fairly rare for a player to get this (something to change and instead make tank armor "inactive" but still purchased?)                                                                                                                                                             |
| Full Shield             | 2.5   | Same as above                                                                                                                                                                                                                                                                                                                                     |
| Tank Bubble             | 2.5   | Same as above - also generally weaker and more situational for when you want to get out of the starting area                                                                                                                                                                                                                                      |
| Friendly Fire Defence   | 1     | I never pick this, although likely as a consequence of never focusing on bouncy bullets                                                                                                                                                                                                                                                           |
| Friendly Fire Immunity  | 1     | I never pick this, although likely as a consequence of never focusing on bouncy bullets or armor                                                                                                                                                                                                                                                  |
| Friendly Bomb Immunity  | 1     | I never pick this, although likely as a consequence of never focusing on bouncy bullets or bombs                                                                                                                                                                                                                                                  |
| Temporary Wall          | 2.5   | Can be good, but often the other RMB upgrades outshine this, especially with this being a limited use (may be worth 2 uses to start and reducing the cost?)                                                                                                                                                                                       |
| Tank Engineering        | 2.5   | Very much linked to the above                                                                                                                                                                                                                                                                                                                     |
| City Builder            | ?     | Never really used this, but I imagine it would be great on those empty levels                                                                                                                                                                                                                                                                     |
| Bigger Bombs            | 2.5   | Bombs generally "take up" a lot of the Attack upgrades and while they can cause the enemy to "freeze", this upgrade doesn't help that. It also can make using bombs to stop bullets more risky, but could be good if bombs destroy all bullets in their range too if they don't already (they don't seem to)                                      |
| Town Destruction        | 1     | This should always be the case, so I never take this                                                                                                                                                                                                                                                                                              |
| City Destruction        | ?     | Never really used this, due to the above, but I imagine it would be great on those busy levels                                                                                                                                                                                                                                                    |
| More Bombs              | 2.5   | Can be good, but again seems to take away from more powerful and interesting Attack abilities (could be worth adding into Mastery to exclude certain abilities? although that would increase the repetitiveness)                                                                                                                                  |
| Big Bullet              | 2.5   | While the base isn't great and often doesn't do much, it's a great alternative to bombs and a good starting point                                                                                                                                                                                                                                 |
| Many Grand Bullets      | 3     | Great, especially on Ships. Very much needed if any of the other upgrades for big bullets should be taken (although the wording using Grand doesn't make much sense)                                                                                                                                                                              |
| Bouncy Big Bullets      | 3     | Never feels strong, but certainly helps when I take it                                                                                                                                                                                                                                                                                            |
| Bouncy Bullets          | 1.5   | Without extra or faster bullets, this can feel like a downside as you are less reactive to enemies. Could be worth an additional upgrade to address this. Enemies do seem to use this well though and definitely something to look out for in previews                                                                                            |
| Rubber Bullets          | ?     | Seems strong, but not a lot of testing done with it                                                                                                                                                                                                                                                                                               |
| More Bullets            | 4     | Essential for other upgrades and levels with lots of enemies, always a good pick (also extremely good for Ships)                                                                                                                                                                                                                                  |
| Bullet Hell             | 4     | Fun and balance both great                                                                                                                                                                                                                                                                                                                        |
| Ghost Bullets           | ?     | I haven't used this much, although when I have it seemed good                                                                                                                                                                                                                                                                                     |
| Splitting               | 5     | A clear strong enemy upgrade, but I wouldn't change it                                                                                                                                                                                                                                                                                            |
| Power Up                | 2     | Enemies focusing on themselves can help the player a lot, but if they don't take advantage of the first 5-10 seconds, it can be tricky with the extra powerful enemies                                                                                                                                                                            |
| Bank Shots              | ?     | Unknown, by the time enemies get this there's enough happening that you'd never notice it                                                                                                                                                                                                                                                         |
| Money Money Money (MMM) | 4     | A large investment if got early, but essential for longer runs                                                                                                                                                                                                                                                                                    |
| Interesting             | 2     | Often just worse than the above, as it's very tricky to save Gold while the enemies scale so quickly                                                                                                                                                                                                                                              |
| Cheaper Re-rolls        | 2     | Goes some way to help re-rolls, but could just skip the 3 and have it start as 2 and this set it to 1                                                                                                                                                                                                                                             |
| Even Cheaper Re-Rolls   | 2     | Goes some way to help re-rolls, but could just skip this one with the above                                                                                                                                                                                                                                                                       |
| Free Re-rolls           | 2.5   | Re-rolls being sometimes free is great, but never truly enhances a build                                                                                                                                                                                                                                                                          |
| Scraps                  | 3     | Good, but typically more tricky to use than MMM                                                                                                                                                                                                                                                                                                   |
| Friendly                | 4     | Very strong with enemies, yours will often lose a 1v1 to the typical enemy tank, but starting with them can be strong                                                                                                                                                                                                                             |
| Better Friendlies       | 4     | Essentially if you have friendlies, but very much relies on repairing                                                                                                                                                                                                                                                                             |
| Bombertank              | 2     | Enemies never use bombs that well, but this is essential                                                                                                                                                                                                                                                                                          |
| Quick Reload            | 3.5   | Reload speed is very noticeably slower after you end a run with a few of these, so this is strong                                                                                                                                                                                                                                                 |
| Dash                    | 3.5   | Very tricky to deal with when the enemies use it, but as a player I would say it's the weakest Shift ability                                                                                                                                                                                                                                      |
| Longer Dash             | 3.5   | Same as above, but moreso                                                                                                                                                                                                                                                                                                                         |
| Short Fuse              | 1     | Bad, enemies are smart enough not to walk into them, but often not smart enough to run away, so this never does much                                                                                                                                                                                                                              |
| Shorter Fuse            | 1     | See above                                                                                                                                                                                                                                                                                                                                         |
| Momentum                | 2     | Can be useful in a specific speed build, but outside often skipped                                                                                                                                                                                                                                                                                |
| Extra Life              | 3     | Where it should be in terms of power                                                                                                                                                                                                                                                                                                              |
| Laser Sight             | 2.5   | Not as useful for bouncy shots as expected, and possibly could cost 5-6G instead of 8                                                                                                                                                                                                                                                             |
| Hold                    | 2     | Very rare to use, might be worth unlocking a free hold button instead?                                                                                                                                                                                                                                                                            |
| Jump                    | 4     | Feels great and often strong. Enemies with this are often tricky to deal with especially when they run towards you                                                                                                                                                                                                                                |
| Extra Springs           | 3     | Useful, but typically one jump is much more impactful than the others                                                                                                                                                                                                                                                                             |
| Heavy Landing           | 5     | Feels great and strong - interaction with jump pads was not intentional but adds interest to this                                                                                                                                                                                                                                                 |
| Grapple                 | 3     | Worse than Jump, but can be useful in open levels                                                                                                                                                                                                                                                                                                 |
| Wrap Around             | 4.5   | If used correctly this can make the player almost unstoppable, but that itself is hard and focusing on both sides can be difficult                                                                                                                                                                                                                |
| Oil Trail               | 1     | If a tank is close to you, this doesn't matter, and if they're not they won't hit this. Might be interesting as a temporary thing that it follows you then stays there for the round. It could then have some real synergy with bombs or fire bullets exploding it, but might prove tricky for the AI not to screw itself over when they use this |
| Reactive Armor          | 2.5   | Much stronger in the enemies' hands than yours                                                                                                                                                                                                                                                                                                    |
| Decoy                   | 3.5   | Strong, especially with upgrades                                                                                                                                                                                                                                                                                                                  |
| Remote Detonator        | 1.5   | Due to enemies avoiding your bombs really hard, this never has much use, but can be good if you need your bomb back to stop a bullet                                                                                                                                                                                                              |
| Bounty                  | 3.5   | Feels good and can be often tricky to destroy a specific tank, but is costed to account for this                                                                                                                                                                                                                                                  |
| Long Throw              | 4     | The best bomb upgrade by some way - often the only one I actively take                                                                                                                                                                                                                                                                            |
| Fire Bullet             | 4     | Situational, but in those situations it can be extremely good, as enemies with a lot of armour lose it so quickly - could benefit from some more interesting upgrades with how fire works and it interacting differently with bombs, barrels and ice                                                                                              |
| Melting Point           | 3     | Even more situational than the above                                                                                                                                                                                                                                                                                                              |
| Burn Through            | 3     | More situational, but can be useful                                                                                                                                                                                                                                                                                                               |
| Wildfire                | 4     | Great feeling, and very strong especially against Mother tanks                                                                                                                                                                                                                                                                                    |
| Frost Bullet            | 3     | Less use cases than the fire and lightning - could also benefit from some more interesting upgrades with how frost works and it interacting differently with water                                                                                                                                                                                |
| Deep Freeze             | 3.5   | Goes some way to make frost viable                                                                                                                                                                                                                                                                                                                |
| Lingering Frost         | 3.5   | Goes some way to make frost viable                                                                                                                                                                                                                                                                                                                |
| Numbing Cold            | 4     | Best of the frost upgrades                                                                                                                                                                                                                                                                                                                        |
| Lightning Bullet        | 4.5   | Strongest of the three elements, although I am fine with there being a strongest one - insulated bullets or bullet hell both being good counters                                                                                                                                                                                                  |
| Longer Arcs             | 3.5   | Never feels like it does much, but likely is                                                                                                                                                                                                                                                                                                      |
| Chain Lightning         | 5     | An autopick if you're using lightning                                                                                                                                                                                                                                                                                                             |
| Static Charge           | 5     | An autopick if you're using lightning                                                                                                                                                                                                                                                                                                             |
| Forked Lightning        | 4     | Very useful and makes lightning even better                                                                                                                                                                                                                                                                                                       |
| Portals                 | ?     | Never really tried                                                                                                                                                                                                                                                                                                                                |
| Bulldozer               | 2.5   | Feels great, but rarely does much                                                                                                                                                                                                                                                                                                                 |
| Extra Fuel              | 2.5   | As above                                                                                                                                                                                                                                                                                                                                          |
| Bounce Pads             | 1     | Makes the map look busier for no real benefit, may be worth retiring?                                                                                                                                                                                                                                                                             |
| Earthquake              | 2.5   | Very satisfying, but rarely makes a functional impact                                                                                                                                                                                                                                                                                             |
| Tunnel                  | 3     | Good, but not as good as it would seem as you often get stuck with it                                                                                                                                                                                                                                                                             |
| Extra Shovels           | 3     | Helps with the above, but taking this really commits you to tunnel over jump/grappl                                                                                                                                                                                                                                                               |
| Drift                   | 3     | When it happens, it's great, although making it happen can prove tricky                                                                                                                                                                                                                                                                           |
| Slipstream              | 2.5   | Feels good, but often leads you running into another bullet                                                                                                                                                                                                                                                                                       |
| Afterimage              | ?     | Never really taken and I often forget it's a thing                                                                                                                                                                                                                                                                                                |
| Rewind                  | 4     | Strong, but at 15G it should be                                                                                                                                                                                                                                                                                                                   |
| Scout                   | 2     | Re-rolling the map can be good, but the other effect does nothing. Likely needs reworking as re-rolling the map isn't as flavorful as the other effect but the only reason to take this                                                                                                                                                           |
| Wandering Decoy         | 3.5   | Makes decoys better and lot a fair amount longer                                                                                                                                                                                                                                                                                                  |
| Extra Decoys            | 4     | More decoys immediately makes it stronger                                                                                                                                                                                                                                                                                                         |
| Explosive Decoy         | 3.5   | Can be good against enemies than run towards it, but otherwise doesn't do much                                                                                                                                                                                                                                                                    |
| Tough Decoy             | 4.5   | Great, making decoys already better than a friendly                                                                                                                                                                                                                                                                                               |
| Armed Decoy             | 4.5   | Even better, making decoys clearly stronger than friendlies despite the slower speed                                                                                                                                                                                                                                                              |
| Unstoppable             | 3.5   | Feels good when it happens, but typically doesn't                                                                                                                                                                                                                                                                                                 |
| Wrecking Ball           | ?     | Not used, but I would imagine it'd feel good                                                                                                                                                                                                                                                                                                      |
| Salvage                 | 4     | Autopick for big bullets                                                                                                                                                                                                                                                                                                                          |
| Homing Shells           | 4     | Its cost makes it tricky to justify buying, but typically does well when bought                                                                                                                                                                                                                                                                   |
| Shrapnel                | 4     | Strong, but can be tricky if you hit a close enemy                                                                                                                                                                                                                                                                                                |
| Elemental Shells        | 5     | Great                                                                                                                                                                                                                                                                                                                                             |
| Armor Repair            | 4     | Autopick for armor builds, although a true cost sink                                                                                                                                                                                                                                                                                              |
| Friendly Repair         | 5     | Autopick for friendly builds, can be a cost sink if you have three or more                                                                                                                                                                                                                                                                        |
| Insulated Bullets       | 5     | Crucial upgrade if they have lightning                                                                                                                                                                                                                                                                                                            |
| More Achievements       | 2     | Tricky to justify                                                                                                                                                                                                                                                                                                                                 |
|                         |       |                                                                                                                                                                                                                                                                                                                                                   |

### Achievements

| Achievement         | Difficulty | Notes                                                                                          |
| ------------------- | ---------- | ---------------------------------------------------------------------------------------------- |
| Sniper              | 4          | Very rarely done, but a good one to aim for                                                    |
| Main Fire Only      | 1          | Easiest but essential                                                                          |
| Alternate Fire Only | 4          | Tricky, you need to play a very specific way                                                   |
| Passive             | 5          | Almost impossible                                                                              |
| Broken Down         | 4          | Seems easier in theory than it ends up being                                                   |
| Speedrun            | 2          | On lower levels this can be great, on higher it's typically impossible - may need some scaling |
| Bank Shot Artist    | 3          | Requires bouncy bullets, but easy once you have them                                           |
| Deflector           | 1          | Typically just happens                                                                         |
| Friendly Enemy Fire | 2          | Fairly random, but also fairly common                                                          |
| Demolition Expert   | 5          | Never happens, one upgrade could possibly get this, but it'd never be worth it                 |
| Very Close Quarters | 2          | Can happen, although typically not intentionally                                               |
| Long Range          | 2          | Can happen and feels good when it does                                                         |
