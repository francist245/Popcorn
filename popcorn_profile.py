import json
import os
from copy import deepcopy
from pathlib import Path

from popcorn_config import (
    COSMETIC_UNLOCKS,
    DEFAULT_PROFILE_PATH,
    DEFAULT_SETTINGS,
    PROFILE_VERSION,
)


def default_profile():
    return {
        "version": PROFILE_VERSION,
        "xp": 0,
        "corn": 0,
        "records": {
            "classic_wins": 0,
            "blitz_wins": 0,
            "duos_wins": 0,
            "boss_rush_wins": 0,
            "caramel_showdown_wins": 0,
            "best_endless_wave": 0,
            "total_pops": 0,
            "total_bosses_defeated": 0,
            "caramel_defeats": 0,
            "best_boss_streak": 0,
        },
        "boss_defeats": {},
        "unlocked_cosmetics": ["Classic Kernel"],
        "settings": deepcopy(DEFAULT_SETTINGS),
        "rewarded_runs": [],
    }


class ProfileStore:
    def __init__(self, path=None):
        self.path = Path(path or DEFAULT_PROFILE_PATH)
        self.data = default_profile()

    def load(self):
        if not self.path.exists():
            return self.data
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            return self.data
        self.data = self._migrate(loaded)
        return self.data

    def _migrate(self, loaded):
        profile = default_profile()
        if not isinstance(loaded, dict):
            return profile
        for key in ("xp", "corn", "rewarded_runs", "boss_defeats"):
            if key in loaded and isinstance(loaded[key], type(profile[key])):
                profile[key] = loaded[key]
        if isinstance(loaded.get("records"), dict):
            profile["records"].update(loaded["records"])
        if isinstance(loaded.get("settings"), dict):
            profile["settings"].update({
                key: value
                for key, value in loaded["settings"].items()
                if key in DEFAULT_SETTINGS
            })
        cosmetics = loaded.get("unlocked_cosmetics")
        if isinstance(cosmetics, list):
            profile["unlocked_cosmetics"] = list(dict.fromkeys(
                ["Classic Kernel", *cosmetics]
            ))
        profile["version"] = PROFILE_VERSION
        return profile

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.path.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps(self.data, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        os.replace(temp_path, self.path)

    def update_setting(self, name, value):
        if name not in DEFAULT_SETTINGS:
            raise KeyError(name)
        self.data["settings"][name] = value
        self.save()

    def award_run(
        self,
        run_id,
        mode,
        won,
        rounds,
        pops,
        endless_wave=0,
        bosses_defeated=None,
        minions_defeated=0,
    ):
        if run_id in self.data["rewarded_runs"]:
            return None

        bosses_defeated = list(bosses_defeated or [])
        unique_bosses = set(bosses_defeated)
        caramel_defeats = bosses_defeated.count("CARAMEL")
        boss_xp = len(bosses_defeated) * 10
        caramel_bonus = caramel_defeats * 25
        xp = (
            20 + pops * 2 + rounds * 15 + boss_xp
            + minions_defeated * 2 + caramel_bonus + (50 if won else 0)
        )
        corn = (
            5 + pops + rounds * 5 + len(bosses_defeated) * 3
            + minions_defeated + caramel_defeats * 10
            + (20 if won else 0)
        )
        self.data["xp"] += xp
        self.data["corn"] += corn
        self.data["records"]["total_pops"] += pops
        self.data["records"]["total_bosses_defeated"] += len(
            bosses_defeated)
        self.data["records"]["caramel_defeats"] += caramel_defeats
        self.data["records"]["best_boss_streak"] = max(
            self.data["records"]["best_boss_streak"],
            len(bosses_defeated),
        )
        for boss in bosses_defeated:
            self.data["boss_defeats"][boss] = (
                self.data["boss_defeats"].get(boss, 0) + 1
            )
        if won and mode != "endless":
            record_key = f"{mode}_wins"
            if record_key in self.data["records"]:
                self.data["records"][record_key] += 1
        self.data["records"]["best_endless_wave"] = max(
            self.data["records"]["best_endless_wave"], endless_wave
        )

        unlocked = []
        if (
            "CARAMEL" in unique_bosses
            and "Caramel Crown" not in self.data["unlocked_cosmetics"]
        ):
            self.data["unlocked_cosmetics"].append("Caramel Crown")
            unlocked.append("Caramel Crown")
        for threshold, cosmetic in COSMETIC_UNLOCKS:
            if (
                self.data["xp"] >= threshold
                and cosmetic not in self.data["unlocked_cosmetics"]
            ):
                self.data["unlocked_cosmetics"].append(cosmetic)
                unlocked.append(cosmetic)

        self.data["rewarded_runs"].append(run_id)
        self.data["rewarded_runs"] = self.data["rewarded_runs"][-100:]
        self.save()
        milestones = []
        if len(bosses_defeated) >= 1:
            milestones.append("First Boss Down")
        if len(unique_bosses) >= 5:
            milestones.append("Flavor Gauntlet")
        if minions_defeated >= 5:
            milestones.append("Minion Sweeper")
        return {
            "xp": xp,
            "corn": corn,
            "unlocked": unlocked,
            "milestones": milestones,
            "bosses": bosses_defeated,
            "minions": minions_defeated,
        }
