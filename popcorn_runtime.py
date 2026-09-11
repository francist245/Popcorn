import random
import traceback
from pathlib import Path

from popcorn_config import CRASH_LOG_PATH, FIXED_STEP


class RuntimeContext:
    def __init__(self, seed=None):
        seed = random.randrange(2**32) if seed is None else seed
        self.seed = seed
        self.game_rng = random.Random(seed)
        self.fx_rng = random.Random(seed ^ 0x9E3779B9)
        self.accumulator = 0.0

    def advance(self, real_dt):
        self.accumulator += min(max(real_dt, 0.0), 0.25)
        steps = 0
        while self.accumulator >= FIXED_STEP:
            self.accumulator -= FIXED_STEP
            steps += 1
        return steps


class ProjectileGrid:
    def __init__(self, cell_size=120):
        self.cell_size = cell_size
        self.cells = {}

    def rebuild(self, projectiles):
        self.cells.clear()
        for projectile in projectiles:
            if projectile.owner == "player":
                continue
            key = (
                int(projectile.x // self.cell_size),
                int(projectile.y // self.cell_size),
            )
            self.cells.setdefault(key, []).append(projectile)
        return self

    def nearby(self, x, y):
        cell_x = int(x // self.cell_size)
        cell_y = int(y // self.cell_size)
        result = []
        for offset_x in (-1, 0, 1):
            for offset_y in (-1, 0, 1):
                result.extend(self.cells.get(
                    (cell_x + offset_x, cell_y + offset_y), ()))
        return result


def write_crash_log(exc, path=None):
    crash_path = Path(path or CRASH_LOG_PATH)
    crash_path.parent.mkdir(parents=True, exist_ok=True)
    crash_path.write_text(
        "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
        encoding="utf-8",
    )
