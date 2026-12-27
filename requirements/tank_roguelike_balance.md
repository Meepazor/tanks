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

| Upgrade | Cost | Points for each copy | Margin |
|---|---|---|---|
| Tank Armor | 4G | +18 | ±3 |
| Rewind | 10G | +17 | ±4 |
| Faster Shots | 3G | +4 | ±2 |
| Lightning Bullet | 6G | +6 | ±4 |
| More Bullets | 3G | +3 | ±2 |
| Extra Springs | 3G | +3 | ±3 |
| Tunnel | 6G | +6 | ±4 |
| Heavy Landing | 5G | +4 | ±4 |
| Jump | 5G | +4 | ±3 |
| Front Shield | 5G | +4 | ±4 |
| Faster Tank | 3G | +2 | ±2 |
| Numbing Cold | 5G | +4 | ±4 |
| Extra Shovels | 3G | +2 | ±4 |
| Dash | 4G | +3 | ±3 |
| Chain Lightning | 7G | +4 | ±4 |
| Lingering Frost | 3G | +2 | ±3 |
| Wrecking Ball | 5G | +3 | ±4 |
| Afterimage | 4G | +2 | ±4 |
| Melting Point | 4G | +2 | ±3 |
| Many Grand Bullets | 4G | +2 | ±3 |
| Smaller Tank | 3G | +1 | ±2 |
| Momentum | 5G | +2 | ±3 |
| Frost Bullet | 5G | +2 | ±3 |
| Fire Bullet | 5G | +2 | ±3 |
| Extra Fuel | 3G | +1 | ±3 |
| City Destruction | 8G | +3 | ±5 |
| Deep Freeze | 4G | +2 | ±3 |
| Wandering Decoy | 4G | +2 | ±4 |
| Static Charge | 5G | +2 | ±4 |
| Quick Reload | 2G | +1 | ±2 |
| Wildfire | 7G | +2 | ±4 |
| Full Shield | 8G | +3 | ±5 |
| Forked Lightning | 5G | +2 | ±4 |
| Ghost Bullets | 8G | +2 | ±4 |
| Friendly Fire Defence | 6G | +2 | ±3 |
| Bullet Hell | 10G | +2 | ±5 |
| Insulated Bullets | 4G | +1 | ±3 |
| Friendly | 4G | +1 | ±2 |
| Remote Detonator | 4G | +1 | ±3 |
| Town Destruction | 4G | 0 | ±4 |
| Longer Arcs | 3G | 0 | ±3 |
| Reactive Armor | 5G | 0 | ±4 |
| Unstoppable | 5G | 0 | ±4 |
| Earthquake | 5G | 0 | ±3 |
| Slipstream | 4G | 0 | ±2 |
| Bouncy Big Bullets | 7G | 0 | ±4 |
| Tough Decoy | 6G | 0 | ±4 |
| Burn Through | 5G | 0 | ±4 |
| Long Throw | 3G | 0 | ±3 |
| Grapple | 4G | 0 | ±3 |
| Friendly Bomb Immunity | 6G | -1 | ±5 |
| Shorter Fuse | 3G | 0 | ±4 |
| Better Friendlies | 5G | -1 | ±4 |
| Homing Shells | 6G | -1 | ±4 |
| Bulldozer | 6G | -1 | ±3 |
| Tank Engineering | 3G | -1 | ±4 |
| Shrapnel | 6G | -2 | ±4 |
| Bounce Pads | 4G | -1 | ±2 |
| Short Fuse | 4G | -1 | ±4 |
| Oil Trail | 5G | -2 | ±3 |
| Salvage | 5G | -2 | ±4 |
| City Builder | 6G | -2 | ±5 |
| Decoy | 5G | -2 | ±4 |
| Big Bullet | 6G | -3 | ±4 |
| Temporary Wall | 8G | -4 | ±5 |
| Tank Bubble | 8G | -4 | ±5 |
| More Bombs | 4G | -2 | ±3 |
| Elemental Shells | 4G | -2 | ±4 |
| Extra Decoys | 6G | -4 | ±4 |
| Friendly Fire Immunity | 6G | -4 | ±4 |
| Armed Decoy | 8G | -6 | ±4 |
| Longer Dash | 3G | -2 | ±3 |
| Drift | 4G | -4 | ±2 |
| Bigger Bombs | 4G | -5 | ±3 |
| Bouncy Bullets | 3G | -6 | ±2 |
| Explosive Decoy | 5G | -16 | ±4 |
| Rubber Bullets | 6G | -27 | ±3 |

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
