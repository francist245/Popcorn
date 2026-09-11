# Popcorn Salt and Caramel's Showdown Context Map

Review status: **APPROVED FOR IMPLEMENTATION**

## Context Map

### Files to Modify

| File | Purpose | Changes Needed |
|------|---------|----------------|
| `popcorn.py` | Boss definitions, mode setup, state transitions, HUD, and result screens | Reduce Salt's speed, health, projectile pressure, and ring pressure; add the `caramel_showdown` mode as one direct Caramel encounter with supporting AI kernels, extra player health, dedicated presentation, and one-round victory routing. |
| `popcorn_config.py` | Shared runtime and persistence constants | Add the Caramel's Showdown round duration and advance the profile schema for its win record. |
| `popcorn_profile.py` | Versioned records and run rewards | Add `caramel_showdown_wins` with backward-compatible migration through the existing default-record merge. |
| `test_popcorn.py` | Headless gameplay, timing, persistence, and rendering contracts | Prove Salt is measurably easier, the sixth mode selects and configures Caramel correctly, one completed showdown reaches victory, rewards persist once, and all modes stay within the timer contract. |
| `release_smoke.py` | End-to-end headless mode smoke | Include `caramel_showdown` and require all six modes to complete a round. |
| `GAME_REVIEW.md` | Maintained product/release review | Record the sixth mode, Salt rebalance, and updated validation evidence. |
| `docs/PROGRESSION.md` | Boss ladder and reward documentation | Describe Salt's accessible second-boss tuning and the direct Caramel encounter. |
| `docs/STEAM_EARLY_ACCESS.md` | Accurate current feature disclosure | Change the advertised mode count from five to six and describe Caramel's Showdown. |

### Dependencies (may need updates)

| File | Relationship |
|------|--------------|
| `popcorn_runtime.py` | Supplies deterministic gameplay and cosmetic RNG streams used by every new-mode fixture. |
| `popcorn_input.py` | Existing up/down/confirm actions drive the expanded mode list without new controls. |
| `popcorn_audio.py` | Existing battle, danger, victory, and defeat tracks are reused; no new binary asset is required. |
| `popcorn_render.py` | Existing cached fonts and surfaces support the compact six-entry mode menu. |

### Test Files

| Test | Coverage |
|------|----------|
| `test_popcorn.py` | Salt tuning, Caramel selection/setup, one-round victory, profile migration/reward, deterministic draw, and mode timing. |
| `release_smoke.py` | Full headless round completion for Classic, Blitz, Endless, Duos, Boss Rush, and Caramel's Showdown. |

### Reference Patterns

| File | Pattern |
|------|---------|
| `popcorn.py::setup_round()` | Existing per-mode setup branches and explicit boss scaling. |
| `popcorn.py::handle_keydown()` | Existing mode selection and one-round Blitz victory routing. |
| `popcorn.py::draw_round_intro()` | Existing mode-specific intro presentation. |
| `popcorn_profile.py::default_profile()` | Additive records with backward-compatible migration by merging loaded records into current defaults. |
| `test_popcorn.py::test_caramel_rewards_persist_and_unlock_crown_once()` | Persistent Caramel reward and idempotency pattern. |

### Risk Assessment

- [x] Breaking changes to public API: the supported mode-key set expands from five to six; existing keys remain unchanged.
- [x] Database migrations needed: no database exists; profile JSON advances additively and old profiles migrate through defaults.
- [x] Configuration changes required: add one explicit round-duration entry and profile-version increment.
- [x] Existing dirty worktree: the action-survival, Caramel, minion, modularization, and release files predate this request and must be preserved.
- [x] UI fit risk: six vertical cards require compact spacing so the final entry and controls hint remain on-screen at 1100x800.
- [x] Balance risk: Salt must become easier without losing its shotgun/ring identity; tests will assert lower pressure rather than removing mechanics.

## Reviewed implementation decision

- Salt remains the second boss and keeps both crystal spread and Salt Ring.
- Its base movement, health, projectile speed, burst size, firing frequency, ability frequency,
  ring lifetime, closing speed, and inward push are reduced through explicit data-backed values.
- Caramel's Showdown is a sixth, one-round mode: the player receives five HP and fights Caramel
  alongside eight AI kernels for up to 90 seconds. It is distinct from Boss Rush because it jumps
  directly to Caramel and retains the battle-royale crowd.
- Winning increments a dedicated persistent `caramel_showdown_wins` record and retains the
  existing Caramel Crown/reward path.
