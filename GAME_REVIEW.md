# Popcorn Game Review

Reviewed: 2026-09-11

## Experience Review

| Area | Assessment |
|---|---|
| Opening experience | Mode and kernel selection establish identity, but the former two-second combat countdown delayed the first meaningful action after two confirmation screens. The count-in is now one second and the first automatic shot occurs on the next simulation frame. |
| Pacing / conversion | Classic keeps its tested 45-75 second first-boss target. Boss health now converts into visible phase breaks at 66% and 33%, including a one-second ability-cooldown reward so progress immediately changes play. |
| Combat | Movement plus automatic aim/fire remains accessible. Abilities preserve the one-button identity, while friendly projectile filtering and deterministic targeting protect readability. |
| AI | Kernels dodge local enemy threats through the projectile grid and react to the nearest active boss. Five Blitz bosses activate in a readable stagger; minion attacks are independently telegraphed. |
| Boss scaling | Five bosses culminate in Caramel. Salt remains boss two but now has lower health and speed, a slower three-crystal spread, gentler rings, and a softer Salt Shard so its difficulty fits its place in the ladder. |
| Reward loop | Terminal wins persist as soon as the final round completes, while run IDs keep later result-screen confirmation idempotent. Every boss-defeat event contributes XP/corn and records; unique boss names are used only for one-time unlock logic. Caramel grants a bonus and unlocks the Caramel Crown; Caramel's Showdown wins have their own record. |
| Audio hooks | Procedural tracks and SFX are cached; shot, hit, phase, ability, pop, victory, and defeat events are wired. Independent music/SFX volumes persist. |
| Feedback / graphics | Boss health/phase HUD, phase-break banners, shockwaves, particles, hit flashes, danger music, kill feed, and reward screens provide layered feedback. |
| Accessibility | Automatic fire, keyboard/controller actions, keyboard P/ESC pause, held controller D-pad movement, reduced flash, reduced shake, high contrast, and volume controls are present. |
| Code structure | Runtime, config, audio, input, profile, rendering, and Steam boundaries are separated from the remaining gameplay monolith. |
| Performance | Fonts/surfaces are cached, projectile queries use a grid, RNG streams are separated, and projectiles/particles/shockwaves are capped. |
| Replayability | Six modes, three kernel abilities, five bosses, five thematic minions, seeded simulation, boss mastery, milestones, and cosmetics support repeat runs. Caramel's Showdown provides a direct one-round finale. |

## Implemented in This Pass

- Reduced combat count-in from two seconds to one.
- Added boss phase-break announcements, shockwaves, HUD phase labels, and a one-second ability cooldown reward.
- Added regression coverage for first-action timing and phase-break rewards.
- Added Caramel as the fifth/final boss with sticky pools, cascade attacks, bespoke visuals, phases, rewards, and Toffee Imp minions.
- Added a distinct telegraphed minion for every boss, two-spawn per-boss limits, an eight-minion global cap, expiry, cleanup, and deterministic tests.
- Added profile version 2 boss mastery, Caramel Crown, Flavor Gauntlet, and Minion Sweeper progression.
- Rebalanced Salt as the second boss by reducing its movement, health, firing cadence, projectile speed, spread count, ring pressure, and minion pressure.
- Added Caramel's Showdown as a sixth mode: one 90-second Caramel battle with eight AI allies and five player HP.
- Added profile version 3 migration and a persistent `caramel_showdown_wins` record.
- Persisted terminal victories at round completion, retained idempotent Enter-to-victory routing, and extended the Showdown smoke through profile reload.
- Preserved repeated boss defeats for rewards and records while keeping crown and Flavor Gauntlet checks unique by boss name.
- Added held D-pad movement with neutral/disconnect clearing, keyboard P pause, non-overlapping combat HUD rows, and defeated-boss hazard cleanup.

## Remaining Bounded Opportunities

- Add richer between-round choices beyond kernel selection.
- Expose control remapping and text scaling before a broad PC release.
- Continue profiling five-boss Blitz on low-end integrated graphics.

## Validation

- Status: **passed** compilation, **37 tests**, and release smoke for all six modes.
- `python -m unittest -q`
- `python release_smoke.py`
- `python -m py_compile popcorn.py popcorn_*.py release_smoke.py`
