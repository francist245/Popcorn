# Progression and Boss Ladder

## Run Goal

Classic and Boss Rush now form a five-boss flavor gauntlet:

1. Butter
2. Salt
3. Fire
4. Microwave
5. **Caramel**

Caramel is the balanced finale: three-shot caramel fans, a telegraphed Caramel Cascade, sticky pools, three combat phases, and the Toffee Imp minion. Classic HP scaling is intentionally shallow enough for every boss to remain beatable inside its timer.

Salt remains the second boss. Its three-crystal spread, slower movement and shots, longer
ability cooldown, gentler closing rings, and softer Salt Shards provide a clearer step up
from Butter without the former mid-run difficulty spike.

## Caramel's Showdown

Caramel's Showdown is a sixth, one-round mode that jumps directly to the final boss. The
player enters with five HP and eight AI kernel allies, with 90 seconds to defeat Caramel.
The encounter retains Caramel's phases, Caramel Cascade, sticky pools, and Toffee Imps.

## Boss Minions

| Boss | Minion | Attack |
|---|---|---|
| Butter | Butter Blob | slow aimed glob |
| Salt | Salt Shard | narrow crystal spread |
| Fire | Ember Pop | radial ember burst |
| Microwave | Static Spark | rotating cross wave |
| Caramel | Toffee Imp | five-shot caramel fan |

One minion is telegraphed at each boss phase break. Each boss can therefore create at most two per encounter, the global live cap is eight, and every minion expires after twelve seconds. Boss defeat clears its minions, and round completion depends only on boss defeat, preventing minion softlocks.

## Persistent Rewards

Profile schema version 3 records boss defeats, Caramel defeats, Caramel's Showdown wins,
best boss streak, and total bosses defeated. Existing profiles migrate additively with a
zeroed Showdown record. Every boss-defeat event, including repeated bosses in Duos and
Endless, contributes to records and XP/corn. Defeating Caramel unlocks the **Caramel
Crown** cosmetic once; defeating all five unique boss types in one run awards the
**Flavor Gauntlet** milestone. Terminal victories are saved when the final round completes,
before the player advances from the round-complete screen.
