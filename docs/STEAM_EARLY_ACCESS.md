# Popcorn Battle Royale Early Access

## Current playable state

Popcorn Battle Royale is a single-player action-survival game with six modes, three kernel abilities, automatic attacks, five phased bosses, bounded boss minions, persistent XP/corn rewards, cosmetic unlocks, keyboard/controller input, and accessibility settings.

The current boss ladder culminates in **Caramel**, whose sticky pools and Toffee Imp minions create the final Classic/Boss Rush escalation. **Caramel's Showdown** is a direct one-round version of that fight with eight AI allies and five player HP. Salt remains the second boss with an intentionally gentler pressure curve. Profile version 3 tracks every boss defeat, Showdown wins, and the Caramel Crown; terminal victories are saved immediately when their final round completes.

The current build does not include online multiplayer, Steam achievements, cloud saves, or a final content-complete progression system. The `steam_integration.py` adapter is intentionally a no-op until a Steamworks SDK integration is configured and tested.

## Player controls

- Move: WASD, arrow keys, controller left stick, or controller D-pad
- Ability/confirm: Space, Enter, or controller primary button
- Pause/back: Escape or controller secondary/start button
- Retry after a run: R

## Validation

```powershell
python -m unittest -q test_popcorn.py
python release_smoke.py
```

## Windows build

```powershell
.\build_windows.ps1
```

The executable is created at `dist\PopcornBattleRoyale.exe`.

## Early Access disclosure

The game should be sold only on the strength of its current playable content. Roadmap items must not be represented as guaranteed features or guaranteed delivery dates. Store-page controller, accessibility, mode, and progression claims must match the validated build.
