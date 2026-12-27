# Tank Roguelike: Progress Against a Full Game

How the game compares with a typical ~£10 indie roguelike, as a frame of reference only. It isn't planned for sale.

**Last updated:** 27 December 2026

**Overall: about 55%** (was 35–40% at the first review)

These percentages are judgements based on the code, the design documents and simulated fights. They don't come from playing the game, so they can't say how fun or fair it feels. "100%" means what a player would expect for about £10, not perfection.

## Where it stands

| Area                            | First review | Now    | Why                                                                                                                                                          |
| ------------------------------- | ------------ | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Upgrades and builds             | 80–90%       | 85–90% | 100 upgrades, many of which combine well. Still the standout                                                                                                 |
| Core systems (map, Shop, saves) | 70–80%       | 80%    | All working. The map only offers fights, with no other kinds of stop                                                                                         |
| Enemies                         | 35%          | 40%    | They move around the level properly and use its features, but all share one basic body and way of fighting                                                   |
| Level variety                   | 25%          | 70%    | Eight wall layouts, and four themed paths, each with its own feature, colours and level goal. Bosses still fight on ordinary levels                          |
| Bosses                          | 15%          | 50%    | Four bosses with their own attacks, but a long run will repeat them, and none changes as it is damaged except the Mother Tank                                |
| Art, sound and feel             | 25%          | 40%    | Shake, debris, trails and three tunes. The art is still simple shapes, and the sounds are basic                                                              |
| Reasons to come back            | 15%          | 50%    | Planes and Ships are unlocked by playing, and each has its own Mastery, which buys permanent starting upgrades. Runs still have no ending                    |
| Teaching, options and controls  | 20%          | 65%    | Tutorial, controls page and options. No key rebinding or controller support                                                                                  |

The overall figure isn't a plain average. Content, presentation and balance count for more, as they take most of the work in a finished game.

## What's missing, in order

1. **Balance from real play.** The first upgrade check is in tank_roguelike_balance.md. There are now 100 upgrades, three modes and four themed paths, and automated checks can only show that they work, not that they are fair. Ships and the newer enemy movement have had the least testing. This matters more than any new feature.
2. **Distinct enemy types.** Every normal enemy is the same tank with different upgrades. Four or five kinds that ask for different tactics would freshen every level. For example:
    - a sniper that stays far away and shows where it is aiming
    - a slow, heavily armoured tank that can only be hurt from behind
    - a fast one that rushes in and explodes
    - a support tank that shields the others
3. **An ending.** A final boss around Position 12, with endless play afterwards, would give each run a goal.
4. **Other stops on the map.** Events, free repairs or risky trades would make choosing a route about more than its colour.
5. **More to unlock.** Mastery now lets players build their own starting tank. Harder difficulty levels would balance that out, and give strong players a reason to replay each mode.
6. **Presentation.** More detailed art, richer sounds and more music. This is the largest remaining job, and the hardest to do with code alone.

New upgrades and new modes are the two things it needs least at the moment. Each one adds to the balancing in point 1.

## Is pygame still the right choice?

**Yes, for now.** The game is about 7,000 lines of Python, so moving to an engine such as Godot would mean rewriting a lot without adding anything the player would notice.

- **Speed:** a typical step of a fight takes about 0.2 ms. Drawing a busy level at 1080p typically takes about 9 ms of the 16.7 ms available for 60 frames a second
- **Limits:** very crowded fights (around 35–50 tanks) can still have an occasional slow moment, and 4K is close to the limit
- **When to reconsider:** for phone, console or web versions, for heavy lighting and particle effects, or for far more tanks on screen

The combat rules don't depend on pygame, so the drawing could be moved to the graphics card later without rewriting them.

## History

| Date | Overall | What changed |
|---|---|---|
| First review | 35–40% | 98 upgrades, the map, Shop, saves and Past Saves |
| 27 December 2026 | 50% | Bosses, themed levels, impact effects, tutorial, options, more music, Planes and Ships modes, better enemy movement |
| 27 December 2026 | 50–55% | First balance pass, and Mastery that carries over between runs |
| 27 December 2026 | 55% | Four level goals, and an option for enemies to share upgrades |
| 27 December 2026 | 55% | Eight wall layouts, which take level variety from 60% to 70% |
| 27 December 2026 | 55% | Separate Mastery for each mode, and a simpler start menu |

## Updating this file

After a significant change, update the date, the affected rows, the list of what's missing and the overall figure, then add a line to the history. Leave the _First review_ column as it is. Small fixes and number changes don't need an entry.
