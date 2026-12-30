# Tank Roguelike: Progress Against a Full Game

How the game compares with a typical ~£10 indie roguelike, as a frame of reference only. It isn't planned for sale.

**Last updated:** 30 December 2026

**Overall: about 60–65%** (was 35–40% at the first review)

These percentages are judgements based on the code, the design documents and simulated fights. They don't come from playing the game, so they can't say how fun or fair it feels. "100%" means what a player would expect for about £10, not perfection.

## Where it stands

| Area                            | First review | Now    | Why                                                                                                                                                                        |
| ------------------------------- | ------------ | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Upgrades and builds             | 80–90%       | 85–90% | 97 upgrades, many of which combine well.  Still the standout                                                                                                               |
| Core systems (map, Shop, saves) | 70–80%       | 80%    | All working. The map only offers fights, with no other kinds of stop                                                                                                       |
| Enemies                         | 35%          | 60%    | Sniper, Rusher, Heavy and Support each look and fight differently in all four modes, mixed with basic enemies. Later levels bring no new types                             |
| Level variety                   | 25%          | 75%    | Eight wall layouts, four themed paths with their own feature, colours and goal, and an arena for each final boss. Other bosses use ordinary levels                         |
| Bosses                          | 15%          | 65%    | Four bosses with their own attacks, and a stronger final version of each with set upgrades and an extra effect. None has phases                                            |
| Art, sound and feel             | 25%          | 40%    | Shake, debris, trails and four tunes. The art is still simple shapes, and the sounds are basic                                                                             |
| Reasons to come back            | 15%          | 80%    | A final boss to beat for a victory, three modes to unlock, six Challenge Levels in each mode, which change the rules and have their own Mastery, and records for each mode |
| Teaching, options and controls  | 20%          | 65%    | Tutorial, controls page and options. No key rebinding or controller support                                                                                                |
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
| 28 December 2026 | 60%     | Trains mode, and a final boss with its own arena at Position 12                                                     |
| 28 December 2026 | 60%     | A victory screen for beating the final boss, and victories in Past Saves                                            |
| 28 December 2026 | 60%     | First balance changes from human testing: bombs, armor, re-rolls, Hold, achievements, the Heavy and the Ram         |
| 30 December 2026 | 60–65%  | Challenge Levels A to F in every mode, each with its own Mastery                                                    |
| 30 December 2026 | 60–65%  | The losing screens say what destroyed you, and run records for each mode                                            |
| 30 December 2026 | 60-65%  | Removing rework details from this file                                                                              |

## Updating this file

After a significant change, update the date, the affected rows, the list of what's missing and the overall figure, then add a line to the history. Leave the _First review_ column as it is. Small fixes and number changes don't need an entry.

When something new is added that players can see, read or hear, add it to the checklist in _Making everything players see and hear yourself_.
