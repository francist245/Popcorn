---
goal: Transform Popcorn Battle Royale into a paced action-survival game with direct player agency
version: 1.1
date_created: 2026-08-18
last_updated: 2026-08-18
owner: Popcorn Battle Royale
status: 'Completed'
tags: [feature, gameplay, pacing, boss, ux, testing]
---

# Introduction

![Status: Completed](https://img.shields.io/badge/status-Completed-brightgreen)

This plan converts the reviewed survival prototype into an accessible action-survival game. The first implementation phase delivers a killable phased boss, automatic player attacks, shorter rounds, corrected navigation, pause support, and regression tests without requiring external assets.

## 1. Requirements & Constraints

- **REQ-001**: The player must automatically attack the nearest living boss during active play.
- **REQ-002**: Every boss must expose health, damage handling, phase transitions, and a defeated state.
- **REQ-003**: A round must complete when every boss in that round is defeated.
- **REQ-004**: Classic Round 1 must target a 45-to-75-second boss defeat for a stationary unobstructed attacker.
- **REQ-005**: Classic, Blitz, Endless, Duos, and Boss Rush round timers must not exceed 90 seconds.
- **REQ-006**: The How to Play menu item must open an instructions screen.
- **REQ-007**: Escape during active play must pause rather than abandon the run.
- **REQ-008**: Endless Wave 5 countdown rendering must not raise an index error.
- **REQ-009**: Victory text must describe the selected game mode accurately.
- **REQ-010**: Generated music must be cached after first creation to prevent repeated transition stalls.
- **REQ-011**: A versioned player profile must persist XP, corn currency, records, unlocked cosmetics, and accessibility/audio settings.
- **REQ-012**: Every completed or failed run must produce a deterministic reward summary and update personal records exactly once.
- **REQ-013**: Keyboard and game-controller input must support menu navigation, movement, ability activation, pause, retry, and confirmation.
- **REQ-014**: Reduced-flash, reduced-shake, high-contrast, music-volume, and SFX-volume settings must take effect without restarting.
- **REQ-015**: Gameplay randomness and cosmetic randomness must use independent seeded random-number generators.
- **REQ-016**: Runtime gameplay timing must use elapsed seconds while preserving a deterministic fixed simulation step for tests.
- **REQ-017**: Release validation must include compilation, unit tests, a headless smoke run, and a distributable Windows build command.
- **CON-001**: Preserve Python 3.12 and Pygame CE compatibility.
- **CON-002**: Do not add external runtime dependencies or binary assets in Phase 1.
- **CON-003**: Preserve all five existing game modes and three kernel abilities.
- **GUD-001**: Keep controls accessible: movement plus one ability button; automatic fire requires no additional input.
- **GUD-002**: Keep gameplay constants explicit and testable.
- **PAT-001**: Extend existing `Projectile`, `RoundEnemy`, and `PopcornGame` behavior before performing the later module split.

## 2. Implementation Steps

### Implementation Phase 1

- GOAL-001: Deliver the first playable action-survival vertical slice and remove immediate release blockers.

| Task | Description | Completed | Date |
|------|-------------|-----------|------|
| TASK-001 | Update `C:\Users\turic\Popcorn\popcorn.py` constants and `Projectile` to support player-owned attacks, explicit damage, 90-second maximum rounds, and boss health values. | ✅ | 2026-08-18 |
| TASK-002 | Update `RoundEnemy` in `C:\Users\turic\Popcorn\popcorn.py` with `max_hp`, `hp`, `alive`, `phase`, `take_damage()`, phase scaling at 66% and 33%, and defeated rendering. | ✅ | 2026-08-18 |
| TASK-003 | Update `PopcornGame.update()` in `C:\Users\turic\Popcorn\popcorn.py` to auto-fire at living bosses, resolve friendly projectile collisions, create boss-defeat effects, and end rounds when all bosses are defeated. | ✅ | 2026-08-18 |
| TASK-004 | Add How to Play and pause states, correct Endless countdown indexing, update mode descriptions, show boss health in the HUD, and render mode-specific victory copy in `C:\Users\turic\Popcorn\popcorn.py`. | ✅ | 2026-08-18 |
| TASK-005 | Cache procedural music by track name in `PopcornGame.play_music()` so a generated track is reused after its first transition. | ✅ | 2026-08-18 |
| TASK-006 | Create `C:\Users\turic\Popcorn\test_popcorn.py` with headless tests for boss damage/phases, player auto-fire, round completion, pause navigation, How to Play routing, music caching, and Endless Wave 5 rendering. | ✅ | 2026-08-18 |
| TASK-007 | Run compilation, unit tests, and deterministic pacing probes; tune Classic Butter health until the unobstructed defeat time is between 45 and 75 seconds. | ✅ | 2026-08-18 |

### Implementation Phase 2

- GOAL-002: Add reward persistence, stronger feedback, and production-quality audio.

| Task | Description | Completed | Date |
|------|-------------|-----------|------|
| TASK-008 | Add a versioned JSON profile containing XP, corn currency, records, settings, and unlocked cosmetics. | ✅ | 2026-08-18 |
| TASK-009 | Create `C:\Users\turic\Popcorn\popcorn_audio.py` with cached generated hit, shot, ability, shield, pop, victory, defeat, and UI sounds plus independent music and SFX volume controls; wire events from `popcorn.py`. | ✅ | 2026-08-18 |
| TASK-010 | Add deterministic post-round XP/corn rewards, personal-best updates, cosmetic unlock presentation, and one-button retry to `popcorn.py` using the profile service. | ✅ | 2026-08-18 |
| TASK-011 | Add keyboard and controller input normalization, a settings screen, reduced-flash, reduced-shake, high-contrast, music-volume, and SFX-volume controls. | ✅ | 2026-08-18 |

### Implementation Phase 3

- GOAL-003: Modularize, optimize, and prepare the project for Steam Early Access.

| Task | Description | Completed | Date |
|------|-------------|-----------|------|
| TASK-012 | Create `popcorn_config.py`, `popcorn_profile.py`, `popcorn_input.py`, `popcorn_runtime.py`, and `popcorn_render.py`; move configuration, persistence, input mapping, runtime timing/randomness, and render caches out of `popcorn.py`. | ✅ | 2026-08-18 |
| TASK-013 | Replace gameplay calls to module-global `random` with `RuntimeContext.game_rng` and route cosmetic particles/jitter through `RuntimeContext.fx_rng`; prove draw calls do not change gameplay outcomes. | ✅ | 2026-08-18 |
| TASK-014 | Add `RuntimeContext.advance(real_dt)` fixed-step timing, retain timers as deterministic fixed-step units equivalent to seconds, and add deterministic 30/60/120-Hz equivalence tests. | ✅ | 2026-08-18 |
| TASK-015 | Cache fonts and reusable translucent surfaces, use squared-distance collision checks, cap particles/projectiles, add a uniform-grid projectile query for AI, and certify average headless software draw cost below 16.7ms for Classic and Blitz. | ✅ | 2026-08-18 |
| TASK-016 | Add `requirements.txt`, `build_windows.ps1`, `release_smoke.py`, crash logging, `steam_integration.py` no-op adapter interfaces, and `docs/STEAM_EARLY_ACCESS.md` with accurate current-state disclosure and release commands. | ✅ | 2026-08-18 |

### Implementation Phase 4

- GOAL-004: Perform a complete rubber-duck release-candidate review and repair every reproducible blocker introduced or exposed by Phases 1-3.

| Task | Description | Completed | Date |
|------|-------------|-----------|------|
| TASK-017 | Execute menu, settings, mode selection, round start, early combat, phase transition, victory, defeat, pause, retry, and profile-reload journeys using automated state assertions. | ✅ | 2026-08-18 |
| TASK-018 | Execute deterministic campaigns for all five modes across at least ten seeds and verify no crashes, duplicate rewards, impossible timers, inactive-boss targeting, or invalid state transitions. | ✅ | 2026-08-18 |
| TASK-019 | Run a focused code review of the complete Popcorn diff, fix every high-confidence correctness issue, and add a regression test for each repaired defect. | ✅ | 2026-08-18 |
| TASK-020 | Mark this plan Completed only after compilation, all tests, smoke validation, and performance certification pass. | ✅ | 2026-08-18 |

## 3. Alternatives

- **ALT-001**: Preserve a pure passive survival game. Rejected because it does not address the review's central player-agency and boss-progression findings.
- **ALT-002**: Implement full kernel-versus-kernel PvP immediately. Deferred because it substantially increases AI, balance, readability, and content scope before the core boss-combat loop is proven.
- **ALT-003**: Rewrite the monolith before changing gameplay. Deferred because a tested vertical slice is required to define stable module boundaries.

## 4. Dependencies

- **DEP-001**: Python 3.12.
- **DEP-002**: Pygame CE 2.5 or later.
- **DEP-003**: SDL dummy video and audio drivers for headless automated tests.

## 5. Files

- **FILE-001**: `C:\Users\turic\Popcorn\popcorn.py` - current game implementation and Phase 1 gameplay changes.
- **FILE-002**: `C:\Users\turic\Popcorn\test_popcorn.py` - Phase 1 automated regression and pacing tests.
- **FILE-003**: `C:\Users\turic\Popcorn\plan\feature-popcorn-action-survival-1.md` - implementation roadmap and execution status.
- **FILE-004**: `C:\Users\turic\Popcorn\popcorn_config.py` - content-independent runtime constants and mode configuration.
- **FILE-005**: `C:\Users\turic\Popcorn\popcorn_profile.py` - versioned profile persistence, rewards, records, settings, and unlocks.
- **FILE-006**: `C:\Users\turic\Popcorn\popcorn_audio.py` - cached procedural music and event sound management.
- **FILE-007**: `C:\Users\turic\Popcorn\popcorn_input.py` - keyboard/controller action normalization.
- **FILE-008**: `C:\Users\turic\Popcorn\popcorn_runtime.py` - fixed-step clock, independent RNG streams, crash logging, and runtime caps.
- **FILE-009**: `C:\Users\turic\Popcorn\popcorn_render.py` - font and reusable-surface caches.
- **FILE-010**: `C:\Users\turic\Popcorn\release_smoke.py` - headless release-candidate smoke validation.
- **FILE-011**: `C:\Users\turic\Popcorn\build_windows.ps1` - reproducible PyInstaller build entry point.
- **FILE-012**: `C:\Users\turic\Popcorn\steam_integration.py` - optional no-op Steam adapter boundary.
- **FILE-013**: `C:\Users\turic\Popcorn\docs\STEAM_EARLY_ACCESS.md` - release instructions and Early Access disclosure.

## 6. Testing

- **TEST-001**: Verify a boss enters Phase 2 at or below 66% HP and Phase 3 at or below 33% HP exactly once.
- **TEST-002**: Verify player-owned projectiles damage bosses and never damage kernels.
- **TEST-003**: Verify active play automatically creates a player projectile when a living boss exists.
- **TEST-004**: Verify the round enters `round_end` after all active bosses are defeated.
- **TEST-005**: Verify How to Play and pause state transitions, including resume and return-to-menu controls.
- **TEST-006**: Verify Endless Wave 5 countdown renders without an exception.
- **TEST-007**: Verify each music generator is called at most once per cached track.
- **TEST-008**: Verify Classic Butter's deterministic unobstructed defeat time is between 45 and 75 seconds.
- **TEST-009**: Verify profile migration, atomic saving, reward idempotency, records, settings, and cosmetic unlocks.
- **TEST-010**: Verify controller events map to the same actions as keyboard events.
- **TEST-011**: Verify gameplay outcomes are unchanged when draw frequency differs.
- **TEST-012**: Verify 30-Hz, 60-Hz, and 120-Hz real-time stepping produces equivalent fixed-step gameplay outcomes.
- **TEST-013**: Verify Classic and Blitz software-render averages remain below 16.7ms in the release performance probe.
- **TEST-014**: Verify the release smoke journey covers every state and all five game modes without an exception.

## 7. Risks & Assumptions

- **RISK-001**: Automatic fire can increase projectile and draw load; Phase 1 must cap fire rate and projectile lifetime.
- **RISK-002**: Boss health may make multi-boss modes impossible unless per-mode health scaling is applied.
- **RISK-003**: Existing random boss targeting makes deterministic full-run balance noisy; pacing certification must isolate unobstructed player damage.
- **ASSUMPTION-001**: Automatic fire is the most accessible first implementation for the intended younger audience.
- **ASSUMPTION-002**: Existing boss attack patterns remain suitable while health and phases are introduced.
- **ASSUMPTION-003**: Phase 1 may retain the single-file architecture provided tests cover the new seams.

## 8. Related Specifications / Further Reading

[Steamworks Early Access](https://partner.steamgames.com/doc/store/earlyaccess)

[Pygame Documentation](https://pyga.me/docs/)
